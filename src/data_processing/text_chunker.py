"""
Text Chunker - Chatbot Perda Kota Pekanbaru
============================================
Modul untuk memecah teks dokumen Perda menjadi chunks yang optimal
untuk embedding dan retrieval. Setiap chunk menyimpan metadata
dari Perda induknya.
"""

import json
import logging
from pathlib import Path
from typing import Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from tqdm import tqdm

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import (
    CHUNK_SIZE, CHUNK_OVERLAP, SEPARATORS,
    DATA_PROCESSED_DIR, METADATA_DIR
)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_perda_metadata(metadata_path: str = None) -> list:
    """
    Memuat metadata Perda dari file JSON.

    Args:
        metadata_path: Path ke file perda_metadata.json

    Returns:
        List metadata Perda
    """
    if metadata_path is None:
        metadata_path = METADATA_DIR / "perda_metadata.json"

    metadata_path = Path(metadata_path)

    if not metadata_path.exists():
        logger.warning(f"File metadata tidak ditemukan: {metadata_path}")
        return []

    with open(metadata_path, 'r', encoding='utf-8') as f:
        metadata = json.load(f)

    logger.info(f"Dimuat {len(metadata)} metadata Perda")
    return metadata


def get_metadata_for_file(filename: str, all_metadata: list) -> dict:
    """
    Mencari metadata yang cocok untuk file tertentu.

    Args:
        filename: Nama file PDF/TXT (tanpa extension)
        all_metadata: List seluruh metadata Perda

    Returns:
        Metadata yang cocok, atau metadata default
    """
    for meta in all_metadata:
        # Cocokkan berdasarkan file_pdf (tanpa extension)
        pdf_name = Path(meta.get("file_pdf", "")).stem
        if pdf_name == filename:
            return meta

    # Default metadata jika tidak ditemukan
    return {
        "id": f"perda_{filename}",
        "judul": filename,
        "tema": "Belum Diklasifikasi",
        "topik": "Belum Diklasifikasi",
        "subtopik": [],
        "file_pdf": f"{filename}.pdf"
    }


def create_text_splitter(
    chunk_size: int = None,
    chunk_overlap: int = None,
    separators: list = None
) -> RecursiveCharacterTextSplitter:
    """
    Membuat text splitter dengan parameter yang dikonfigurasi.

    Args:
        chunk_size: Ukuran chunk (default dari config.py)
        chunk_overlap: Overlap antar chunk (default dari config.py)
        separators: Daftar separator (default dari config.py)

    Returns:
        RecursiveCharacterTextSplitter yang dikonfigurasi
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or CHUNK_SIZE,
        chunk_overlap=chunk_overlap or CHUNK_OVERLAP,
        separators=separators or SEPARATORS,
        length_function=len,
        is_separator_regex=False,
    )


def chunk_single_document(
    text: str,
    metadata: dict,
    text_splitter: RecursiveCharacterTextSplitter = None
) -> list:
    """
    Memecah satu dokumen menjadi chunks dengan metadata.

    Args:
        text: Teks dokumen lengkap
        metadata: Metadata Perda (tema, topik, subtopik, dll.)
        text_splitter: Text splitter yang digunakan (opsional)

    Returns:
        List of dicts, masing-masing berisi 'text' dan 'metadata'
    """
    if text_splitter is None:
        text_splitter = create_text_splitter()

    # Split teks
    chunks_text = text_splitter.split_text(text)

    # Buat chunks dengan metadata
    chunks = []
    for i, chunk_text in enumerate(chunks_text):
        chunk = {
            "text": chunk_text,
            "metadata": {
                "perda_id": metadata.get("id", "unknown"),
                "judul_perda": metadata.get("judul", "Unknown"),
                "nomor": metadata.get("nomor", ""),
                "tahun": metadata.get("tahun", ""),
                "tema": metadata.get("tema", "Belum Diklasifikasi"),
                "topik": metadata.get("topik", "Belum Diklasifikasi"),
                "subtopik": metadata.get("subtopik", []),
                "file_pdf": metadata.get("file_pdf", ""),
                "chunk_id": f"{metadata.get('id', 'unknown')}_chunk_{i:04d}",
                "chunk_index": i,
                "total_chunks": len(chunks_text),
            }
        }
        chunks.append(chunk)

    return chunks


def chunk_all_documents(
    processed_dir: str = None,
    metadata_path: str = None,
    chunk_size: int = None,
    chunk_overlap: int = None
) -> list:
    """
    Memproses semua dokumen teks di direktori processed.
    Mengembalikan seluruh chunks dengan metadata.

    Args:
        processed_dir: Direktori berisi file .txt hasil ekstraksi
        metadata_path: Path ke perda_metadata.json
        chunk_size: Ukuran chunk (opsional, default dari config)
        chunk_overlap: Overlap chunk (opsional, default dari config)

    Returns:
        List seluruh chunks dari semua dokumen
    """
    processed_dir = Path(processed_dir) if processed_dir else DATA_PROCESSED_DIR

    # Muat metadata
    all_metadata = load_perda_metadata(metadata_path)

    # Buat text splitter
    text_splitter = create_text_splitter(chunk_size, chunk_overlap)

    # Cari semua file teks
    all_txt_files = sorted(processed_dir.glob("*.txt"))

    if not all_txt_files:
        logger.warning(f"Tidak ada file .txt ditemukan di {processed_dir}")
        return []

    txt_files = all_txt_files

    logger.info(f"Memproses SELURUH {len(txt_files)} dokumen dengan chunk_size={chunk_size or CHUNK_SIZE}, "
                f"overlap={chunk_overlap or CHUNK_OVERLAP}")
    logger.info("=" * 60)

    all_chunks = []

    for txt_path in tqdm(txt_files, desc="Chunking dokumen"):
        # Baca teks
        with open(txt_path, 'r', encoding='utf-8') as f:
            text = f.read()

        if not text.strip():
            logger.warning(f"File kosong: {txt_path.name}")
            continue

        # Cari metadata yang cocok
        filename = txt_path.stem
        metadata = get_metadata_for_file(filename, all_metadata)

        # Chunk dokumen
        chunks = chunk_single_document(text, metadata, text_splitter)
        all_chunks.extend(chunks)

        logger.info(f"  {txt_path.name}: {len(chunks)} chunks")

    logger.info("=" * 60)
    logger.info(f"TOTAL: {len(all_chunks)} chunks dari {len(txt_files)} dokumen")

    return all_chunks


def save_chunks_to_json(chunks: list, output_path: str = None) -> str:
    """
    Menyimpan chunks ke file JSON (untuk inspeksi/debug).

    Args:
        chunks: List chunks yang akan disimpan
        output_path: Path file output

    Returns:
        Path file yang disimpan
    """
    if output_path is None:
        output_path = DATA_PROCESSED_DIR / "all_chunks.json"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Konversi subtopik list ke string untuk JSON
    serializable_chunks = []
    for chunk in chunks:
        c = chunk.copy()
        meta = c["metadata"].copy()
        if isinstance(meta.get("subtopik"), list):
            meta["subtopik"] = ", ".join(meta["subtopik"])
        c["metadata"] = meta
        serializable_chunks.append(c)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(serializable_chunks, f, ensure_ascii=False, indent=2)

    logger.info(f"Chunks disimpan ke: {output_path}")
    return str(output_path)


# ============================================
# Jalankan langsung untuk testing
# ============================================
if __name__ == "__main__":
    print("=" * 60)
    print("Text Chunker - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)

    chunks = chunk_all_documents()

    if chunks:
        print(f"\nTotal chunks: {len(chunks)}")
        print(f"\nContoh chunk pertama:")
        print(f"  Text (100 char): {chunks[0]['text'][:100]}...")
        print(f"  Metadata: {chunks[0]['metadata']}")

        # Simpan ke JSON untuk inspeksi
        save_chunks_to_json(chunks)
    else:
        print("\nTidak ada chunks yang dihasilkan.")
        print("Pastikan folder data/processed/ berisi file .txt hasil ekstraksi.")
