"""
Reindex ChromaDB - Chatbot Perda Kota Pekanbaru
===============================================
Membangun ulang ChromaDB dengan model embedding yang sedang aktif (lihat
config.EMBEDDING_PROVIDER / HF_EMBEDDING_MODEL) TANPA perlu data mentah XLSX/PDF.

Cara kerja: membaca seluruh dokumen + metadata dari ChromaDB lama, mem-backup
direktori lama, lalu meng-embed ulang semua dokumen dengan model baru.

Berguna saat berganti model embedding (mis. dari all-MiniLM-L6-v2 English ke
model multilingual) — dimensi vektor berbeda sehingga ChromaDB WAJIB dibangun ulang.

Penggunaan:
    python reindex_chromadb.py
"""

import shutil
import time
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))

import chromadb
from config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, HF_EMBEDDING_MODEL, EMBEDDING_PROVIDER


def read_documents_from(path: Path):
    """Baca semua dokumen + metadata dari sebuah direktori ChromaDB."""
    client = chromadb.PersistentClient(path=str(path))
    col = client.get_collection(CHROMA_COLLECTION_NAME)
    data = col.get(include=["documents", "metadatas"])
    docs = data["documents"]
    metas = data["metadatas"]
    print(f"   Terbaca {len(docs)} dokumen dari {path}.")
    return docs, metas


def main():
    t0 = time.time()
    print("=" * 60)
    print("REINDEX CHROMADB - Chatbot Perda Pekanbaru")
    print("=" * 60)
    print(f"Provider embedding : {EMBEDDING_PROVIDER}")
    print(f"Model HF           : {HF_EMBEDDING_MODEL}")
    print("-" * 60)

    if not CHROMA_PERSIST_DIR.exists():
        print(f"❌ ChromaDB tidak ditemukan di {CHROMA_PERSIST_DIR}. Batal.")
        return

    # STEP 1: Backup dulu (pure file copy, TANPA membuka client agar dir target
    # tidak terkunci di Windows). Dokumen lalu dibaca DARI backup.
    backup_dir = CHROMA_PERSIST_DIR.parent / (CHROMA_PERSIST_DIR.name + "_backup")
    print(f"STEP 1: Backup ChromaDB lama -> {backup_dir}")
    if backup_dir.exists():
        shutil.rmtree(backup_dir)
    shutil.copytree(CHROMA_PERSIST_DIR, backup_dir)

    print("STEP 2: Menghapus ChromaDB lama (dir target belum pernah dibuka)...")
    shutil.rmtree(CHROMA_PERSIST_DIR)

    print("STEP 3: Membaca dokumen dari backup & membangun ulang...")
    docs, metas = read_documents_from(backup_dir)
    if not docs:
        print("❌ Tidak ada dokumen terbaca dari backup. Batal.")
        return

    from src.rag.embeddings import get_embedding_function
    from src.rag.vector_store import create_vector_store

    embeddings = get_embedding_function()
    chunks_dict = [{"text": d, "metadata": m or {}} for d, m in zip(docs, metas)]

    print(f"   Meng-embed ulang {len(chunks_dict)} dokumen (bisa beberapa menit di CPU)...")
    vs = create_vector_store(chunks_dict, embeddings)

    try:
        cnt = vs._collection.count()
    except Exception:
        cnt = "?"
    dim = len(embeddings.embed_query("uji dimensi"))
    print("-" * 60)
    print(f"[OK] Selesai. Chunks tersimpan: {cnt} | dimensi vektor: {dim}")
    print(f"   Backup lama ada di: {backup_dir}")
    print(f"   Waktu total: {time.time() - t0:.1f} detik")
    print("=" * 60)


if __name__ == "__main__":
    main()
