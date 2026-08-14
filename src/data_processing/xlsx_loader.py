"""
XLSX Loader - Chatbot Perda Kota Pekanbaru
==========================================
Modul untuk memuat, menormalisasi, dan mendeduplikasi data Perda
dari file Excel yang telah dikurasi secara manual.

Mendukung 3 file Excel:
- DATA 1.xlsx : PERDA Kota Pekanbaru
- DATA 2.xlsx : PERWA Kota Pekanbaru (no. 12-31)
- DATA 3.xlsx : PERWA Kota Pekanbaru (no. 1-11 & spesifik)
"""

import logging
import re
from pathlib import Path
from typing import List, Optional

import openpyxl
from langchain_core.documents import Document

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import DATA_RAW_DIR

logger = logging.getLogger(__name__)

# Folder curated di dalam data/raw
CURATED_DIR = DATA_RAW_DIR / "curated"

# Pola kode rekening APBD berjenjang, mis. "5.1.02.01" / "5.1.02.01.01.0029".
# Dipakai untuk menandai chunk tabel anggaran secara spesifik (bukan tabel tarif).
_REKENING_RE = re.compile(r"\d\.\d{1,2}\.\d{2}\.\d{2}")

# Nama file Excel
XLSX_FILES = ["DATA 1.xlsx", "DATA 2.xlsx", "DATA 3.xlsx"]

# Koreksi jenis untuk baris yang salah tempat file (Perda yang terlanjur
# dikurasi di file PERWA). Tanpa koreksi ini, perda_id ChromaDB tidak cocok
# dengan taksonomi graph (mis. taksonomi: PERDA-10-2021, ChromaDB: PERWA-10-2021)
# sehingga filter Stage-2 tidak pernah menemukan dokumennya.
# Format: (nomor, tahun, penggalan judul unik) -> jenis benar
JENIS_OVERRIDES = [
    ("10", "2021", "NARKO", "PERDA"),   # Fasilitasi P4GN
    ("9", "2014", "PASAR", "PERDA"),    # Pengelolaan Pasar Rakyat
    ("1", "2024", "PDRD", "PERDA"),     # Pajak Daerah & Retribusi Daerah
]


def _effective_jenis(jenis_default: str, nomor: str, tahun: str, judul: str) -> str:
    """Jenis final sebuah baris: default dari file, kecuali ada override."""
    judul_up = (judul or "").upper()
    for no, th, frag, jenis in JENIS_OVERRIDES:
        if nomor == no and tahun == th and frag in judul_up:
            return jenis
    return jenis_default


def _normalize_value(val) -> Optional[str]:
    """Normalisasi satu nilai sel Excel menjadi string bersih."""
    if val is None:
        return None
    s = str(val).strip()
    # Hapus newline berlebih di dalam satu sel
    s = re.sub(r'\s*\n\s*', ' ', s)
    s = re.sub(r'\s{2,}', ' ', s)
    return s if s else None


def _infer_jenis(no_perda_raw: str) -> str:
    """
    Menentukan jenis peraturan (PERDA vs PERWA) berdasarkan nomor.
    Nomor > 11 umumnya adalah PERWA dalam dataset ini, tapi kita
    deteksi berdasarkan kolom yang ada di masing-masing file.
    """
    try:
        no = float(no_perda_raw)
        # PERDA memiliki nomor 1-10 pada DATA 1 (tahun tertentu)
        # Tidak bisa 100% dari nomor saja — gunakan konteks default
        return "PERDA" if no <= 10 else "PERWA"
    except (ValueError, TypeError):
        return "PERDA"


def _build_perda_id(jenis: str, no: str, tahun: str) -> str:
    """Membangun perda_id unik: e.g. 'PERDA-5-2021' atau 'PERWA-12-2023'."""
    no_clean = re.sub(r'\.0$', '', str(no).strip())
    no_clean = no_clean.lstrip('0') or '0'  # '02' -> '2' agar konsisten dgn taksonomi
    tahun_clean = re.sub(r'\.0$', '', str(tahun).strip())
    # Ambil hanya 4 digit tahun
    tahun_match = re.search(r'(20\d{2})', tahun_clean)
    tahun_clean = tahun_match.group(1) if tahun_match else tahun_clean
    return f"{jenis}-{no_clean}-{tahun_clean}"


def _load_single_xlsx(filepath: Path, jenis_default: str = "PERDA") -> List[Document]:
    """
    Memuat satu file XLSX dan mengonversinya ke list LangChain Document.

    Args:
        filepath: Path ke file xlsx
        jenis_default: Jenis peraturan default ('PERDA' atau 'PERWA')

    Returns:
        List dokumen, setiap dokumen = satu baris/chunk
    """
    logger.info(f"  Memuat: {filepath.name}")
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    ws = wb.active

    # Ambil header dari baris pertama
    raw_headers = [cell.value for cell in next(ws.iter_rows(max_row=1))]
    headers = [str(h).strip().lower() if h else None for h in raw_headers]

    # Mapping nama kolom yang mungkin berbeda antar file
    COL_MAP = {
        'no_perda': ['no_perda'],
        'tahun_perda': ['tahun_perda'],
        'jenis': ['jenis'],
        'judul': ['judul'],
        'chunk_type': ['chunk_type'],
        'bab': ['bab'],
        'pasal': ['pasal'],
        'ayat': ['ayat'],
        'isi': ['isi'],
        'item': ['item'],
        'tgl_ditetapkan': ['tgl_ditetapkan'],
    }

    col_idx = {}
    for field, aliases in COL_MAP.items():
        for alias in aliases:
            if alias in headers:
                col_idx[field] = headers.index(alias)
                break

    required = ['no_perda', 'tahun_perda', 'isi']
    for r in required:
        if r not in col_idx:
            logger.warning(f"  Kolom '{r}' tidak ditemukan di {filepath.name}. Dilewati.")
            wb.close()
            return []

    documents = []
    skipped = 0

    for row in ws.iter_rows(min_row=2, values_only=True):
        no_val = row[col_idx['no_perda']] if 'no_perda' in col_idx else None
        tahun_val = row[col_idx['tahun_perda']] if 'tahun_perda' in col_idx else None
        isi_val = row[col_idx['isi']] if 'isi' in col_idx else None

        # Fallback untuk pergeseran kolom (terutama di DATA 3.xlsx baris 1752+)
        # di mana kolom 'isi' bergeser ke kolom ke-9 (index 8) karena adanya kolom 'item'
        if not isi_val and len(row) > 8 and row[8] is not None:
            isi_val = row[8]

        # Skip baris kosong
        if not no_val or not tahun_val or not isi_val:
            skipped += 1
            continue

        no_str = _normalize_value(no_val)
        tahun_str = _normalize_value(tahun_val)
        isi_str = _normalize_value(isi_val)

        if not no_str or not tahun_str or not isi_str:
            skipped += 1
            continue

        # Ekstrak metadata
        judul = _normalize_value(row[col_idx['judul']]) if 'judul' in col_idx else None
        chunk_type = _normalize_value(row[col_idx['chunk_type']]) if 'chunk_type' in col_idx else None
        bab = _normalize_value(row[col_idx['bab']]) if 'bab' in col_idx else None
        pasal = _normalize_value(row[col_idx['pasal']]) if 'pasal' in col_idx else None
        ayat = _normalize_value(row[col_idx['ayat']]) if 'ayat' in col_idx else None

        # Sel Excel numerik terbaca sebagai float ("3.0") — rapikan untuk sitasi
        if pasal:
            pasal = re.sub(r'\.0$', '', pasal)
        if ayat:
            ayat = re.sub(r'\.0$', '', ayat)

        # Normalisasi nomor & tahun (hapus .0 dari float, nol di depan)
        no_clean = re.sub(r'\.0$', '', no_str)
        no_clean = no_clean.lstrip('0') or '0'
        tahun_clean = re.sub(r'\.0$', '', tahun_str)
        tahun_match = re.search(r'(20\d{2})', tahun_clean)
        tahun_clean = tahun_match.group(1) if tahun_match else tahun_clean

        # Jenis: pakai kolom 'jenis' eksplisit bila ada (mis. DATA 4.xlsx campuran),
        # jika tidak, pakai default file + koreksi override.
        jenis_col = _normalize_value(row[col_idx['jenis']]) if 'jenis' in col_idx else None
        if jenis_col and jenis_col.upper() in ("PERDA", "PERWA"):
            jenis_row = jenis_col.upper()
        else:
            jenis_row = _effective_jenis(jenis_default, no_clean, tahun_clean, judul)
        perda_id = _build_perda_id(jenis_row, no_clean, tahun_clean)

        # Buat konten teks yang kaya untuk embedding
        content_parts = []
        if judul:
            content_parts.append(f"Judul: {judul}")
        if chunk_type:
            content_parts.append(f"Bagian: {chunk_type}")
        if bab:
            content_parts.append(f"BAB: {bab}")
        if pasal:
            content_parts.append(f"Pasal {pasal}")
        if ayat:
            content_parts.append(f"Ayat {ayat}")
        content_parts.append(f"\n{isi_str}")

        page_content = " | ".join(content_parts[:4]) + "\n" + isi_str

        # Penanda chunk tabel anggaran APBD — dikecualikan dari retrieval untuk
        # pertanyaan non-anggaran (sumber noise terbesar bagi context precision).
        # PENTING: ditandai SPESIFIK dari pola kode rekening berjenjang APBD
        # (mis. "5.1.02.01.01.0029") atau penanda dokumen SIPD, BUKAN sekadar
        # "banyak angka" — agar tabel tarif/retribusi yang sah (mis. tarif
        # persampahan) TIDAK ikut terbuang.
        is_tabel = "1" if (
            _REKENING_RE.search(isi_str)
            or "SIPD-RI" in isi_str
            or "kode rekening" in isi_str.lower()
        ) else "0"

        # Metadata lengkap untuk filtering dan display
        metadata = {
            "perda_id": perda_id,
            "jenis": jenis_row,
            "nomor": no_clean,
            "tahun": tahun_clean,
            "judul": judul or "",
            "chunk_type": chunk_type or "",
            "bab": bab or "",
            "pasal": pasal or "",
            "ayat": ayat or "",
            "is_tabel_anggaran": is_tabel,
            "source_file": filepath.name,
        }

        documents.append(Document(
            page_content=page_content,
            metadata=metadata
        ))

    wb.close()
    logger.info(f"  → {len(documents)} chunks dimuat, {skipped} baris dilewati")
    return documents


def _deduplicate(docs: List[Document]) -> List[Document]:
    """
    Deduplikasi dokumen berdasarkan kombinasi kunci unik:
    (perda_id, chunk_type, pasal, ayat, isi_penuh)

    Catatan: kunci harus memakai isi KONTEN PENUH, bukan potongan awal —
    prefix page_content ("Judul: ... | Bagian: ...") identik untuk semua
    chunk dari dokumen yang sama sehingga potongan 80 karakter pertama
    membuat chunk berbeda terdeteksi sebagai duplikat palsu.

    Jika duplikat ditemukan, simpan yang pertama (DATA 1 prioritas).
    """
    seen = set()
    unique = []
    dup_count = 0

    for doc in docs:
        m = doc.metadata
        # Key unik: kombinasi identitas chunk
        key = (
            m.get("perda_id", ""),
            m.get("chunk_type", ""),
            m.get("pasal", ""),
            m.get("ayat", ""),
            doc.page_content
        )
        if key not in seen:
            seen.add(key)
            unique.append(doc)
        else:
            dup_count += 1

    logger.info(f"Deduplikasi: {dup_count} duplikat dihapus, {len(unique)} chunk unik tersisa")
    return unique


def load_all_curated_xlsx() -> List[Document]:
    """
    Memuat, menormalisasi, dan mendeduplikasi semua file XLSX
    dari folder data/raw/curated/.

    Returns:
        List[Document]: Semua chunk unik siap di-embed ke ChromaDB
    """
    if not CURATED_DIR.exists():
        logger.error(f"Folder curated tidak ditemukan: {CURATED_DIR}")
        return []

    all_docs: List[Document] = []

    # DATA 1 = PERDA
    file1 = CURATED_DIR / "DATA 1.xlsx"
    if file1.exists():
        docs1 = _load_single_xlsx(file1, jenis_default="PERDA")
        all_docs.extend(docs1)
    else:
        logger.warning(f"DATA 1.xlsx tidak ditemukan di {CURATED_DIR}")

    # DATA 2 = PERWA (no. 12-31)
    file2 = CURATED_DIR / "DATA 2.xlsx"
    if file2.exists():
        docs2 = _load_single_xlsx(file2, jenis_default="PERWA")
        all_docs.extend(docs2)
    else:
        logger.warning(f"DATA 2.xlsx tidak ditemukan di {CURATED_DIR}")

    # DATA 3 = PERWA (no. 1-11 & spesifik)
    file3 = CURATED_DIR / "DATA 3.xlsx"
    if file3.exists():
        docs3 = _load_single_xlsx(file3, jenis_default="PERWA")
        all_docs.extend(docs3)
    else:
        logger.warning(f"DATA 3.xlsx tidak ditemukan di {CURATED_DIR}")

    # DATA 4 = dokumen tambahan hasil ekstraksi otomatis dari PDF yang belum
    # terkurasi manual (campuran PERDA & PERWA; jenis dibaca dari kolom 'jenis').
    file4 = CURATED_DIR / "DATA 4.xlsx"
    if file4.exists():
        docs4 = _load_single_xlsx(file4, jenis_default="PERWA")
        all_docs.extend(docs4)

    logger.info(f"Total sebelum deduplikasi: {len(all_docs)} chunks")

    # Deduplikasi global
    unique_docs = _deduplicate(all_docs)

    return unique_docs


def get_perda_catalog() -> List[dict]:
    """
    Membaca katalog Perda unik (tanpa isi) dari semua XLSX untuk
    keperluan tampilan UI (sidebar daftar Perda).

    Returns:
        List[dict]: List dict dengan keys: jenis, nomor, tahun, judul
    """
    if not CURATED_DIR.exists():
        return []

    catalog = {}

    jenis_map = {
        "DATA 1.xlsx": "PERDA",
        "DATA 2.xlsx": "PERWA",
        "DATA 3.xlsx": "PERWA",
    }

    for fname, jenis in jenis_map.items():
        fpath = CURATED_DIR / fname
        if not fpath.exists():
            continue

        wb = openpyxl.load_workbook(fpath, read_only=True, data_only=True)
        ws = wb.active
        raw_headers = [cell.value for cell in next(ws.iter_rows(max_row=1))]
        headers = [str(h).strip().lower() if h else None for h in raw_headers]

        try:
            idx_no = headers.index('no_perda')
            idx_tahun = headers.index('tahun_perda')
            idx_judul = headers.index('judul')
        except ValueError:
            wb.close()
            continue

        for row in ws.iter_rows(min_row=2, values_only=True):
            no = _normalize_value(row[idx_no])
            tahun = _normalize_value(row[idx_tahun])
            judul = _normalize_value(row[idx_judul])

            if not no or not tahun or not judul:
                continue

            no_clean = re.sub(r'\.0$', '', no)
            no_clean = no_clean.lstrip('0') or '0'
            tahun_clean = re.sub(r'\.0$', '', tahun)
            tahun_match = re.search(r'(20\d{2})', tahun_clean)
            tahun_clean = tahun_match.group(1) if tahun_match else tahun_clean

            jenis_row = _effective_jenis(jenis, no_clean, tahun_clean, judul)
            key = f"{jenis_row}-{no_clean}-{tahun_clean}"
            if key not in catalog:
                catalog[key] = {
                    "perda_id": key,
                    "jenis": jenis_row,
                    "nomor": no_clean,
                    "tahun": tahun_clean,
                    "judul": judul,
                }

        wb.close()

    # Urutkan: PERDA dahulu, lalu PERWA, diurutkan per tahun descending lalu nomor
    result = sorted(
        catalog.values(),
        key=lambda x: (x["jenis"], -int(x["tahun"]) if x["tahun"].isdigit() else 0, x["nomor"])
    )
    return result


# ============================================
# Testing langsung
# ============================================
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s - %(message)s")

    print("=" * 60)
    print("XLSX Loader - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)

    docs = load_all_curated_xlsx()
    print(f"\nTotal chunk unik siap di-embed: {len(docs)}")

    if docs:
        print("\nContoh chunk pertama:")
        print(f"  perda_id  : {docs[0].metadata['perda_id']}")
        print(f"  jenis     : {docs[0].metadata['jenis']}")
        print(f"  judul     : {docs[0].metadata['judul'][:60]}...")
        print(f"  chunk_type: {docs[0].metadata['chunk_type']}")
        print(f"  isi       : {docs[0].page_content[:100]}...")

    print("\nKatalog Perda:")
    catalog = get_perda_catalog()
    print(f"  Total Perda unik: {len(catalog)}")
    for p in catalog[:5]:
        print(f"  [{p['perda_id']}] {p['judul'][:60]}")
    print("  ...")
