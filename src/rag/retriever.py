"""
Two-Stage Retriever - Chatbot Perda Kota Pekanbaru
==================================================
Modul untuk mengintegrasikan pencarian berlapis (Two-Stage Retrieval):
Stage 1: Neo4j (Filter ID Perda berdasarkan kategori taksonomi)
Stage 2: ChromaDB (Pencarian semantik terfilter pada chunk dokumen)
"""

import logging
from typing import List, Dict, Tuple
from langchain_core.documents import Document

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.knowledge_graph.graph_queries import get_related_perda_by_keywords, get_graph_context_for_prompt
from src.rag.vector_store import search_vector_store
from src.rag.reranker import rerank_documents
from config import TOP_K, CANDIDATES_FILTERED, CANDIDATES_GLOBAL, CANDIDATES_STANDARD

logger = logging.getLogger(__name__)

# Pertanyaan yang memang menyasar isi anggaran APBD — chunk tabel kode rekening
# (yang ditandai is_tabel_anggaran) baru disertakan bila pertanyaannya soal APBD.
# Tabel tarif/retribusi TIDAK lagi ditandai sebagai tabel (lihat xlsx_loader),
# jadi selalu ikut terambil tanpa perlu kata kunci khusus.
_APBD_KEYWORDS = (
    "apbd", "anggaran", "belanja daerah", "penjabaran", "pergeseran",
    "kode rekening", "realisasi anggaran", "pembiayaan daerah",
)


def _query_wants_tables(query: str) -> bool:
    q = query.lower()
    return any(kw in q for kw in _APBD_KEYWORDS)


def _dedupe_documents(docs: List[Document]) -> List[Document]:
    """Buang kandidat duplikat (chunk sama bisa muncul di pencarian terfilter & global)."""
    seen = set()
    unique = []
    for doc in docs:
        key = (doc.metadata.get("perda_id", ""), hash(doc.page_content))
        if key not in seen:
            seen.add(key)
            unique.append(doc)
    return unique

def retrieve_context(
    query: str, 
    embeddings, 
    top_k: int = TOP_K,
    use_graph: bool = True
) -> Tuple[str, str, List[Document]]:
    """
    Mengambil konteks dari Neo4j (taksonomi) dan ChromaDB (teks chunk).
    
    Args:
        query: Pertanyaan user
        embeddings: Fungsi embedding
        top_k: Jumlah chunk dokumen yang di-retrieve
        use_graph: Jika True, gunakan Neo4j untuk penyaringan Stage 1
        
    Returns:
        Tuple:
            - graph_context (str): Teks konteks taksonomi untuk dimasukkan ke prompt
            - retrieved_context (str): Teks gabungan dari chunk dokumen hasil retrieval
            - documents (List[Document]): List objek Document asli hasil retrieval
    """
    perda_ids = []
    graph_context = "Tidak ada konteks kategori tematik khusus untuk pertanyaan ini."
    
    # --- STAGE 1: Neo4j Filtering ---
    if use_graph:
        try:
            perda_ids = get_related_perda_by_keywords(query)
            if perda_ids:
                graph_context = get_graph_context_for_prompt(perda_ids)
            else:
                logger.info("Stage 1 (Neo4j) tidak menemukan Perda yang cocok. Menggunakan pencarian global.")
        except Exception as e:
            logger.error(f"Gagal melakukan Stage 1 Retrieval (Neo4j): {e}")
            
    # --- STAGE 2: ChromaDB Semantic Search (pengambilan kandidat) ---
    # Mode graph : kandidat dari pencarian terfilter perda_id hasil Stage-1,
    #              DITAMBAH kandidat global sebagai pengaman recall bila
    #              Stage-1 salah memilih dokumen.
    # Mode standard: kandidat murni dari pencarian global.
    filter_ids = perda_ids if perda_ids else None
    exclude_tables = not _query_wants_tables(query)

    if filter_ids:
        candidates = search_vector_store(
            query=query, embeddings=embeddings,
            perda_ids=filter_ids, top_k=CANDIDATES_FILTERED,
            exclude_tables=exclude_tables,
        )
        candidates += search_vector_store(
            query=query, embeddings=embeddings,
            perda_ids=None, top_k=CANDIDATES_GLOBAL,
            exclude_tables=exclude_tables,
        )
        candidates = _dedupe_documents(candidates)
    else:
        candidates = search_vector_store(
            query=query, embeddings=embeddings,
            perda_ids=None, top_k=CANDIDATES_STANDARD,
            exclude_tables=exclude_tables,
        )

    # --- STAGE 3: Cross-Encoder Reranking ---
    # Pilih top_k konteks terbaik dari kandidat berdasarkan skor pasangan
    # (query, chunk) — jauh lebih presisi daripada cosine similarity saja.
    documents = rerank_documents(query, candidates, top_n=top_k)
    
    # Format dokumen menjadi string tunggal untuk dimasukkan ke prompt
    formatted_chunks = []
    for idx, doc in enumerate(documents, start=1):
        meta = doc.metadata
        source = f"{meta.get('jenis', 'Perda')} No {meta.get('nomor', '-')}/{meta.get('tahun', '-')}"
        chunk_header = f"[Dokumen {idx}] Sumber: {source} | Judul: {meta.get('judul', '-')}"
        formatted_chunks.append(f"{chunk_header}\n{doc.page_content}")
        
    retrieved_context = "\n\n---\n\n".join(formatted_chunks) if formatted_chunks else "Tidak ada dokumen referensi hukum yang relevan ditemukan."
    
    return graph_context, retrieved_context, documents
