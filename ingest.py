"""
Ingest Pipeline - Chatbot Perda Kota Pekanbaru
===============================================
Script utama untuk menjalankan full data pipeline:
1. Ekstrak teks dari PDF
2. Chunk teks menjadi bagian-bagian kecil
3. Embed dan simpan ke ChromaDB

Penggunaan:
    python ingest.py                  # Jalankan full pipeline
    python ingest.py --extract-only   # Hanya ekstrak PDF
    python ingest.py --overwrite      # Timpa file yang sudah ada
"""

import argparse
import time
import logging
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))

from config import DATA_RAW_DIR, DATA_PROCESSED_DIR, CHROMA_PERSIST_DIR
from src.data_processing.pdf_extractor import process_all_pdfs
from src.data_processing.text_chunker import chunk_all_documents, save_chunks_to_json

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("ingest.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)


def run_pipeline(extract_only: bool = False, overwrite: bool = False):
    """
    Menjalankan full ingest pipeline.

    Args:
        extract_only: Jika True, hanya jalankan ekstraksi PDF
        overwrite: Jika True, timpa file yang sudah ada
    """
    start_time = time.time()

    print("\n" + "=" * 60)
    print("🏛️  INGEST PIPELINE - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)

    # ============================================
    # Step 1: Ekstrak teks dari PDF
    # ============================================
    print("\n📄 STEP 1: Ekstraksi teks dari PDF...")
    print("-" * 40)

    pdf_count = len(list(DATA_RAW_DIR.glob("*.pdf")))
    if pdf_count == 0:
        print(f"\n❌ Tidak ada file PDF di {DATA_RAW_DIR}")
        print(f"   Letakkan file PDF Perda di folder tersebut terlebih dahulu.")
        return

    print(f"   Ditemukan {pdf_count} file PDF")
    extract_stats = process_all_pdfs(overwrite=overwrite)

    print(f"\n   ✅ Ekstraksi selesai:")
    print(f"      Berhasil : {extract_stats['berhasil']}")
    print(f"      Gagal    : {extract_stats['gagal']}")
    print(f"      Dilewati : {extract_stats['dilewati']}")

    if extract_only:
        elapsed = time.time() - start_time
        print(f"\n⏱️  Total waktu: {elapsed:.1f} detik")
        return

    # ============================================
    # Step 2: Chunking teks
    # ============================================
    print("\n✂️  STEP 2: Chunking dokumen...")
    print("-" * 40)

    chunks = chunk_all_documents()

    if not chunks:
        print("❌ Tidak ada chunks yang dihasilkan.")
        return

    print(f"\n   ✅ Chunking selesai: {len(chunks)} chunks")

    # Simpan chunks ke JSON untuk inspeksi
    save_chunks_to_json(chunks)

    # ============================================
    # Step 3: Embed dan simpan ke ChromaDB
    # ============================================
    print("\n🔢 STEP 3: Embedding dan penyimpanan ke ChromaDB...")
    print("-" * 40)

    try:
        from src.rag.vector_store import create_vector_store
        from src.rag.embeddings import get_embedding_function

        embeddings = get_embedding_function()
        vector_store = create_vector_store(chunks, embeddings)

        print(f"   ✅ Berhasil disimpan ke ChromaDB ({CHROMA_PERSIST_DIR})")
        print(f"      Total chunks: {len(chunks)}")

    except ImportError:
        print("   ⚠️  Modul RAG belum tersedia.")
        print("      Chunks sudah disimpan sebagai JSON.")
        print("      Jalankan kembali setelah modul RAG selesai dibangun.")
    except Exception as e:
        print(f"   ❌ Error saat embedding: {e}")
        print("      Chunks sudah disimpan sebagai JSON.")

    # ============================================
    # Ringkasan
    # ============================================
    elapsed = time.time() - start_time

    print("\n" + "=" * 60)
    print("📊 RINGKASAN PIPELINE")
    print("=" * 60)
    print(f"   PDF diproses    : {extract_stats['berhasil']}")
    print(f"   Total chunks    : {len(chunks)}")
    print(f"   Waktu total     : {elapsed:.1f} detik")
    print(f"   ChromaDB dir    : {CHROMA_PERSIST_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest Pipeline - Chatbot Perda Kota Pekanbaru"
    )
    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="Hanya jalankan ekstraksi PDF tanpa chunking dan embedding"
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Timpa file yang sudah ada"
    )

    args = parser.parse_args()
    run_pipeline(extract_only=args.extract_only, overwrite=args.overwrite)
