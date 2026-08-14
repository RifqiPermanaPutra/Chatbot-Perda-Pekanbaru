"""
Metadata Builder - Chatbot Perda Kota Pekanbaru
================================================
Modul untuk membangun, memvalidasi, dan mengelola metadata
tematik Peraturan Daerah.
"""

import json
import logging
from pathlib import Path
from typing import Optional
from collections import Counter

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import METADATA_DIR, DATA_RAW_DIR

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_taxonomy(taxonomy_path: str = None) -> dict:
    """
    Memuat hierarki taxonomy (Tema → Topik → Subtopik).

    Args:
        taxonomy_path: Path ke taxonomy.json

    Returns:
        Dictionary taxonomy
    """
    if taxonomy_path is None:
        taxonomy_path = METADATA_DIR / "taxonomy.json"

    with open(taxonomy_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_perda_metadata(metadata_path: str = None) -> list:
    """
    Memuat metadata Perda dari file JSON.

    Args:
        metadata_path: Path ke perda_metadata.json

    Returns:
        List metadata Perda
    """
    if metadata_path is None:
        metadata_path = METADATA_DIR / "perda_metadata.json"

    with open(metadata_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_perda_metadata(metadata: list, metadata_path: str = None) -> None:
    """
    Menyimpan metadata Perda ke file JSON.

    Args:
        metadata: List metadata Perda
        metadata_path: Path ke perda_metadata.json
    """
    if metadata_path is None:
        metadata_path = METADATA_DIR / "perda_metadata.json"

    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    logger.info(f"Metadata disimpan: {len(metadata)} Perda ke {metadata_path}")


def validate_metadata(metadata: list, taxonomy: dict) -> dict:
    """
    Memvalidasi metadata Perda terhadap taxonomy.
    Memeriksa apakah tema, topik, dan subtopik sesuai.

    Args:
        metadata: List metadata Perda
        taxonomy: Dictionary taxonomy

    Returns:
        Dictionary berisi hasil validasi (valid, invalid, warnings)
    """
    results = {
        "valid": [],
        "invalid": [],
        "warnings": [],
        "stats": {}
    }

    # Bangun set tema/topik/subtopik yang valid dari taxonomy
    valid_themes = set()
    valid_topics = {}
    valid_subtopics = {}

    for tema_entry in taxonomy.get("taxonomy", []):
        tema = tema_entry["tema"]
        valid_themes.add(tema)
        valid_topics[tema] = set()

        for topik_entry in tema_entry.get("topik", []):
            topik = topik_entry["nama"]
            valid_topics[tema].add(topik)
            key = f"{tema}|{topik}"
            valid_subtopics[key] = set(topik_entry.get("subtopik", []))

    # Validasi setiap Perda
    for perda in metadata:
        perda_id = perda.get("id", "unknown")
        errors = []

        # Cek field wajib
        required_fields = ["id", "judul", "tema", "topik", "file_pdf"]
        for field in required_fields:
            if not perda.get(field):
                errors.append(f"Field '{field}' kosong atau tidak ada")

        # Cek tema valid
        tema = perda.get("tema", "")
        if tema and tema not in valid_themes and tema != "Belum Diklasifikasi":
            errors.append(f"Tema '{tema}' tidak ada di taxonomy")

        # Cek topik valid
        topik = perda.get("topik", "")
        if tema in valid_topics and topik and topik not in valid_topics.get(tema, set()):
            if topik != "Belum Diklasifikasi":
                errors.append(f"Topik '{topik}' tidak ada di tema '{tema}'")

        # Cek file PDF ada
        file_pdf = perda.get("file_pdf", "")
        pdf_path = DATA_RAW_DIR / file_pdf
        if file_pdf and not pdf_path.exists():
            results["warnings"].append(
                f"[{perda_id}] File PDF tidak ditemukan: {file_pdf}"
            )

        if errors:
            results["invalid"].append({
                "perda_id": perda_id,
                "errors": errors
            })
        else:
            results["valid"].append(perda_id)

    # Statistik
    tema_counter = Counter(p.get("tema", "Unknown") for p in metadata)
    results["stats"] = {
        "total_perda": len(metadata),
        "valid": len(results["valid"]),
        "invalid": len(results["invalid"]),
        "warnings": len(results["warnings"]),
        "per_tema": dict(tema_counter)
    }

    return results


def add_perda(
    metadata: list,
    perda_id: str,
    judul: str,
    nomor: str,
    tahun: int,
    tema: str,
    topik: str,
    subtopik: list,
    file_pdf: str,
    **kwargs
) -> list:
    """
    Menambahkan Perda baru ke metadata.

    Args:
        metadata: List metadata yang ada
        perda_id: ID unik Perda
        judul: Judul lengkap Perda
        nomor: Nomor Perda
        tahun: Tahun penetapan
        tema: Tema tematik
        topik: Topik tematik
        subtopik: List subtopik
        file_pdf: Nama file PDF
        **kwargs: Field tambahan (tanggal_penetapan, status, dll.)

    Returns:
        List metadata yang diperbarui
    """
    # Cek duplikasi
    existing_ids = {p["id"] for p in metadata}
    if perda_id in existing_ids:
        logger.warning(f"Perda '{perda_id}' sudah ada, dilewati.")
        return metadata

    new_perda = {
        "id": perda_id,
        "judul": judul,
        "nomor": nomor,
        "tahun": tahun,
        "jenis": kwargs.get("jenis", "Perda"),
        "tema": tema,
        "topik": topik,
        "subtopik": subtopik,
        "file_pdf": file_pdf,
        "tanggal_penetapan": kwargs.get("tanggal_penetapan", ""),
        "status": kwargs.get("status", "Berlaku")
    }

    metadata.append(new_perda)
    logger.info(f"Ditambahkan: {perda_id} - {judul}")

    return metadata


def print_statistics(metadata: list) -> None:
    """
    Menampilkan statistik metadata Perda.

    Args:
        metadata: List metadata Perda
    """
    print("\n" + "=" * 60)
    print("STATISTIK METADATA PERDA KOTA PEKANBARU")
    print("=" * 60)

    print(f"\nTotal Perda: {len(metadata)}")

    # Per Tema
    tema_counter = Counter(p.get("tema", "Unknown") for p in metadata)
    print(f"\nDistribusi per Tema:")
    for tema, count in tema_counter.most_common():
        print(f"  [{count:3d}] {tema}")

    # Per Tahun
    tahun_counter = Counter(p.get("tahun", "Unknown") for p in metadata)
    print(f"\nDistribusi per Tahun:")
    for tahun, count in sorted(tahun_counter.items()):
        print(f"  [{count:3d}] {tahun}")

    # Status
    status_counter = Counter(p.get("status", "Unknown") for p in metadata)
    print(f"\nDistribusi per Status:")
    for status, count in status_counter.most_common():
        print(f"  [{count:3d}] {status}")

    print("=" * 60)


def list_unclassified_pdfs(metadata: list, raw_dir: str = None) -> list:
    """
    Mencari file PDF yang belum memiliki metadata (belum diklasifikasi).

    Args:
        metadata: List metadata Perda yang ada
        raw_dir: Direktori PDF

    Returns:
        List nama file PDF yang belum diklasifikasi
    """
    raw_dir = Path(raw_dir) if raw_dir else DATA_RAW_DIR

    # File PDF yang sudah punya metadata
    classified_files = {p.get("file_pdf", "") for p in metadata}

    # Semua file PDF di direktori
    all_pdfs = {f.name for f in raw_dir.glob("*.pdf")}

    # Belum diklasifikasi
    unclassified = sorted(all_pdfs - classified_files)

    if unclassified:
        logger.info(f"\n{len(unclassified)} file PDF belum diklasifikasi:")
        for f in unclassified:
            logger.info(f"  - {f}")
    else:
        logger.info("Semua file PDF sudah memiliki metadata.")

    return unclassified


# ============================================
# Jalankan langsung untuk testing
# ============================================
if __name__ == "__main__":
    print("=" * 60)
    print("Metadata Builder - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)

    # Muat data
    taxonomy = load_taxonomy()
    metadata = load_perda_metadata()

    # Tampilkan statistik
    print_statistics(metadata)

    # Validasi
    results = validate_metadata(metadata, taxonomy)
    print(f"\nValidasi:")
    print(f"  Valid   : {results['stats']['valid']}")
    print(f"  Invalid : {results['stats']['invalid']}")
    print(f"  Warnings: {results['stats']['warnings']}")

    if results["invalid"]:
        print(f"\nPerda tidak valid:")
        for item in results["invalid"]:
            print(f"  {item['perda_id']}: {item['errors']}")

    # Cek PDF belum diklasifikasi
    unclassified = list_unclassified_pdfs(metadata)
