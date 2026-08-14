"""
Ingest Curated - Chatbot Perda Kota Pekanbaru
=============================================
Script ingest khusus untuk data yang telah dikurasi secara manual
dari file Excel (XLSX). Menggantikan seluruh isi ChromaDB yang lama
dengan data curated yang lebih bersih.

Penggunaan:
    python ingest_curated.py           # Jalankan full ingest
    python ingest_curated.py --dry-run # Hanya cek tanpa menyimpan ke ChromaDB
"""

import argparse
import logging
import shutil
import time
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))

from config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME
from src.data_processing.xlsx_loader import load_all_curated_xlsx

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("ingest_curated.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)


def reset_chroma_db():
    """Menghapus seluruh direktori ChromaDB untuk memulai dari nol."""
    if CHROMA_PERSIST_DIR.exists():
        logger.info(f"Menghapus ChromaDB lama di: {CHROMA_PERSIST_DIR}")
        shutil.rmtree(CHROMA_PERSIST_DIR)
        logger.info("✅ ChromaDB lama berhasil dihapus")
    else:
        logger.info("ChromaDB belum ada, akan dibuat baru")


def run_curated_ingest(dry_run: bool = False):
    """
    Menjalankan full ingest pipeline dari XLSX ke ChromaDB.

    Args:
        dry_run: Jika True, hanya muat dan hitung chunks tanpa menyimpan ke ChromaDB
    """
    start_time = time.time()

    print("\n" + "=" * 60)
    print("🏛️  INGEST CURATED - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)

    # ============================================
    # Step 1: Muat semua XLSX curated
    # ============================================
    print("\n📊 STEP 1: Memuat data dari file XLSX yang dikurasi...")
    print("-" * 40)

    documents = load_all_curated_xlsx()

    if not documents:
        print("❌ Tidak ada dokumen yang berhasil dimuat. Cek folder data/raw/curated/")
        return

    # Statistik per sumber
    stats_by_file = {}
    stats_by_jenis = {}
    perda_ids = set()

    for doc in documents:
        src = doc.metadata.get("source_file", "unknown")
        jenis = doc.metadata.get("jenis", "unknown")
        stats_by_file[src] = stats_by_file.get(src, 0) + 1
        stats_by_jenis[jenis] = stats_by_jenis.get(jenis, 0) + 1
        perda_ids.add(doc.metadata.get("perda_id", ""))

    print(f"\n   ✅ Total chunks berhasil dimuat: {len(documents)}")
    print(f"   ✅ Total Perda unik           : {len(perda_ids)}")
    print(f"\n   Per file sumber:")
    for fname, count in stats_by_file.items():
        print(f"      {fname:<25} : {count:>5} chunks")
    print(f"\n   Per jenis:")
    for jenis, count in stats_by_jenis.items():
        print(f"      {jenis:<10} : {count:>5} chunks")

    if dry_run:
        elapsed = time.time() - start_time
        print(f"\n🔍 DRY RUN selesai dalam {elapsed:.1f} detik.")
        print("   Tidak ada perubahan yang disimpan ke ChromaDB.")
        return

    # ============================================
    # Step 2: Reset ChromaDB lama
    # ============================================
    print("\n🗑️  STEP 2: Menghapus data ChromaDB lama...")
    print("-" * 40)
    reset_chroma_db()

    # ============================================
    # Step 3: Embed & simpan ke ChromaDB
    # ============================================
    print("\n🔢 STEP 3: Embedding dan penyimpanan ke ChromaDB...")
    print("-" * 40)
    print(f"   Akan menyimpan {len(documents)} chunks...")
    print("   (Proses ini membutuhkan waktu tergantung kecepatan API embedding)")

    try:
        from src.rag.vector_store import create_vector_store
        from src.rag.embeddings import get_embedding_function

        embeddings = get_embedding_function()

        # Konversi Document ke format dict yang diharapkan create_vector_store
        chunks_dict = [
            {"text": doc.page_content, "metadata": doc.metadata}
            for doc in documents
        ]

        vector_store = create_vector_store(chunks_dict, embeddings)

        # Verifikasi jumlah dokumen yang tersimpan
        try:
            stored_count = vector_store._collection.count()
            print(f"\n   ✅ Berhasil disimpan ke ChromaDB")
            print(f"      Chunks tersimpan : {stored_count}")
            print(f"      Lokasi           : {CHROMA_PERSIST_DIR}")
            print(f"      Collection       : {CHROMA_COLLECTION_NAME}")
        except Exception:
            print(f"\n   ✅ Berhasil disimpan ke ChromaDB ({CHROMA_PERSIST_DIR})")

    except ImportError as e:
        print(f"   ❌ Modul RAG tidak tersedia: {e}")
        return
    except Exception as e:
        print(f"   ❌ Error saat embedding/penyimpanan: {e}")
        logger.exception("Detail error embedding:")
        return

    # ============================================
    # Ringkasan akhir
    # ============================================
    elapsed = time.time() - start_time

    print("\n" + "=" * 60)
    print("📊 RINGKASAN INGEST CURATED")
    print("=" * 60)
    print(f"   Total chunks di-ingest : {len(documents)}")
    print(f"   Total Perda unik       : {len(perda_ids)}")
    print(f"   Waktu total            : {elapsed:.1f} detik")
    print(f"   ChromaDB dir           : {CHROMA_PERSIST_DIR}")
    print("=" * 60)
    print("\n✅ Ingest selesai! Chatbot siap menggunakan data curated.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest data XLSX curated ke ChromaDB"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Hanya muat dan hitung chunks tanpa menyimpan ke ChromaDB"
    )
    args = parser.parse_args()

    run_curated_ingest(dry_run=args.dry_run)
