"""
Vector Store Manager - Chatbot Perda Kota Pekanbaru
===================================================
Modul untuk mengelola penyimpanan vektor menggunakan ChromaDB.
Mendukung pembuatan database, penambahan dokumen, dan pencarian
kesamaan dengan penyaringan metadata (metadata filtering).
"""

import logging
import numpy as np
from typing import List, Dict, Optional
from langchain_core.documents import Document
from langchain_chroma import Chroma

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, TOP_K

logger = logging.getLogger(__name__)

def create_vector_store(chunks: List[Dict], embeddings) -> Chroma:
    """
    Membuat database vector store baru dari chunks.
    
    Args:
        chunks: List dictionary chunk teks dan metadatanya
        embeddings: Model/fungsi embedding dari LangChain
        
    Returns:
        Chroma: Objek Chroma Vector Store
    """
    logger.info(f"Membangun database ChromaDB baru di: {CHROMA_PERSIST_DIR}")
    
    # Konversi dictionary chunks ke format LangChain Document
    documents = []
    for chunk in chunks:
        doc = Document(
            page_content=chunk["text"],
            metadata=chunk.get("metadata", {})
        )
        documents.append(doc)
        
    logger.info(f"Memasukkan {len(documents)} dokumen chunks ke ChromaDB...")
    
    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=str(CHROMA_PERSIST_DIR),
        collection_name=CHROMA_COLLECTION_NAME
    )
    
    logger.info("✅ Pembangunan ChromaDB selesai")
    return vector_store

import threading

_VS_INSTANCE = None
_VS_LOCK = threading.Lock()


def get_vector_store(embeddings) -> Chroma:
    """
    Memuat database vector store ChromaDB yang sudah ada (cached singleton).

    Client ChromaDB di-cache sebagai singleton yang thread-safe: pembuatan
    PersistentClient ChromaDB TIDAK aman dipanggil oleh banyak thread sekaligus
    (race pada tenant "default_tenant"). Saat evaluasi RAGAS memproses beberapa
    pertanyaan secara paralel, semua thread berbagi satu client yang sama.
    """
    global _VS_INSTANCE
    if _VS_INSTANCE is None:
        with _VS_LOCK:
            if _VS_INSTANCE is None:
                _VS_INSTANCE = Chroma(
                    persist_directory=str(CHROMA_PERSIST_DIR),
                    embedding_function=embeddings,
                    collection_name=CHROMA_COLLECTION_NAME,
                )
    return _VS_INSTANCE

def _query_with_relevance_scores(
    db: Chroma, query_embedding: List[float], k: int, where: Optional[Dict]
) -> List[Document]:
    """
    Query koleksi Chroma secara langsung dan hitung cosine similarity RIIL
    (bukan skor palsu) antara query dan setiap embedding dokumen tersimpan.
    Skor disisipkan ke doc.metadata['relevance_score'] (rentang umum 0-1).
    """
    raw = db._collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        where=where,
        include=["metadatas", "documents", "embeddings", "distances"],
    )
    if not raw.get("documents") or not raw["documents"][0]:
        return []

    texts = raw["documents"][0]
    metas = raw["metadatas"][0]
    embs = raw["embeddings"][0]
    qvec = np.array(query_embedding)
    qnorm = np.linalg.norm(qvec) + 1e-9

    documents = []
    for text, meta, emb in zip(texts, metas, embs):
        evec = np.array(emb)
        cos_sim = float(np.dot(qvec, evec) / (qnorm * (np.linalg.norm(evec) + 1e-9)))
        meta = dict(meta or {})
        meta["relevance_score"] = round(cos_sim, 4)
        documents.append(Document(page_content=text, metadata=meta))
    return documents


def search_vector_store(
    query: str,
    embeddings,
    perda_ids: Optional[List[str]] = None,
    top_k: int = TOP_K,
    exclude_tables: bool = False
) -> List[Document]:
    """
    Pencarian kesamaan (similarity search) dengan dukungan filter perda_id.
    Setiap dokumen hasil diberi metadata `relevance_score` (cosine similarity
    riil terhadap query) sehingga UI dapat menampilkan skor yang jujur,
    bukan estimasi berbasis urutan indeks.

    Args:
        query: Teks pertanyaan user
        embeddings: Fungsi embedding
        perda_ids: Daftar Perda ID hasil filter Neo4j (opsional)
        top_k: Jumlah hasil pencarian yang diinginkan

    Returns:
        List[Document]: Dokumen-dokumen chunk yang paling relevan
    """
    db = get_vector_store(embeddings)

    # Bangun filter metadata (metadata filtering) jika ada filter perda_id
    conditions = []
    if perda_ids:
        if len(perda_ids) == 1:
            conditions.append({"perda_id": perda_ids[0]})
        else:
            conditions.append({"perda_id": {"$in": perda_ids}})
        logger.info(f"Pencarian ChromaDB difilter untuk Perda IDs: {perda_ids}")
    if exclude_tables:
        # Buang chunk tabel anggaran (APBD) — sumber noise untuk pertanyaan non-anggaran
        conditions.append({"is_tabel_anggaran": {"$ne": "1"}})

    if not conditions:
        search_filter = None
    elif len(conditions) == 1:
        search_filter = conditions[0]
    else:
        search_filter = {"$and": conditions}

    try:
        query_embedding = embeddings.embed_query(query)
        return _query_with_relevance_scores(db, query_embedding, top_k, search_filter)
    except Exception as e:
        logger.error(f"❌ Error saat pencarian di ChromaDB: {e}")
        # Jika filter menyebabkan error (misal format $in tidak didukung), fallback tanpa filter
        if search_filter:
            logger.warning("Mencoba pencarian ulang tanpa metadata filter...")
            try:
                query_embedding = embeddings.embed_query(query)
                return _query_with_relevance_scores(db, query_embedding, top_k, None)
            except Exception as e2:
                logger.error(f"❌ Pencarian ulang tanpa filter juga gagal: {e2}")
        return []
