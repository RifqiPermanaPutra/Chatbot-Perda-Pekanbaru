"""
PDF Extractor - Chatbot Perda Kota Pekanbaru
=============================================
Modul untuk mengekstrak teks dari file PDF Peraturan Daerah.
Menggunakan pdfplumber sebagai extractor utama dengan fallback ke PyPDF2.
"""

import os
import re
import logging
from pathlib import Path
from typing import Optional

import pdfplumber
from PyPDF2 import PdfReader
from tqdm import tqdm

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import DATA_RAW_DIR, DATA_PROCESSED_DIR

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """
    Membersihkan teks hasil ekstraksi PDF secara komprehensif.

    Menangani:
    - Karakter non-printable dan whitespace berlebih
    - Noise stempel/paraf/tanda tangan digital (yA, Lye, Afr?, FFrrt-!-t, dll)
    - Kesalahan OCR umum pada dokumen hukum Indonesia
    - Baris border/dekoratif (===, ---, FrFrFr, dll)
    - Angka tahun yang salah baca (2O21 → 2021, 2O2 1 → 2021)
    - Kata-kata terpotong dan spasi berlebih di tengah kata
    - Penggabungan baris Pasal/Ayat/Huruf/BAB yang terpisah
    """
    # ========================================
    # FASE 0: Pre-processing karakter
    # ========================================
    # Hapus karakter non-printable kecuali newline
    text = re.sub(r'[^\S\n]+', ' ', text)
    # Hapus karakter kontrol unicode
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

    # ========================================
    # FASE 1: Hapus baris border/dekoratif dan noise stempel (sebelum per-line processing)
    # ========================================
    # Hapus baris berisi hanya karakter border/dekoratif (F, r, t, -, !, dll)
    text = re.sub(r'^[FfrRtT\-!\s]{10,}$', '', text, flags=re.MULTILINE)
    # Hapus baris berisi hanya simbol dekoratif
    text = re.sub(r'^[=\-_~\*\+#]{5,}$', '', text, flags=re.MULTILINE)
    # Hapus baris "ITALIKOTA" yang sering muncul di awal
    text = re.sub(r'^ITALIKOTA\b', '', text, flags=re.MULTILINE)

    # ========================================
    # FASE 2: Koreksi OCR karakter spesifik dokumen Pekanbaru
    # ========================================
    # Nama kota dan instansi yang sering salah OCR
    text = re.sub(r'PEI\(ANBARU', 'PEKANBARU', text)
    text = re.sub(r'PEI\{ANBARU', 'PEKANBARU', text)
    text = re.sub(r'PEKANBARY', 'PEKANBARU', text, flags=re.IGNORECASE)
    text = re.sub(r'PBKANBARU', 'PEKANBARU', text, flags=re.IGNORECASE)

    # Kata-kata hukum yang sering salah OCR
    ocr_replacements = {
        # Kata dasar
        r'TE!5TANG': 'TENTANG',
        r'TEITTANG': 'TENTANG',
        r'TE\}TTANG': 'TENTANG',
        r'TENTAI{G': 'TENTANG',
        r'PERATURAIT': 'PERATURAN',
        r'PERATURATV': 'PERATURAN',
        r'PERATURAII': 'PERATURAN',
        r'PERATURAI\{': 'PERATURAN',
        r'PERATURAI\}': 'PERATURAN',
        r'PERATURAITV': 'PERATURAN',
        r'PERATURAJV': 'PERATURAN',
        r'REI\{CANA': 'RENCANA',
        r'REI\}CANA': 'RENCANA',
        r'MENET\{GAH': 'MENENGAH',
        r'MENET\}GAH': 'MENENGAH',
        r'TAHUTT': 'TAHUN',
        r"TAHT'N": 'TAHUN',
        r'DAERAI\{': 'DAERAH',
        r'DAERAI\}': 'DAERAH',
        r'DAERAII': 'DAERAH',
        r'PENGA\\\\MASAN': 'PENGAMASAN',
        r'PENGA\\MASAN': 'PENGAWASAN',
        r'YAI\{G': 'YANG',
        r"TT'HAN": 'TUHAN',
        r'WALI\(OTA': 'WALIKOTA',
        r'WALII\(OTA': 'WALIKOTA',
    }
    for pattern, replacement in ocr_replacements.items():
        text = re.sub(pattern, replacement, text)

    # Huruf O/o yang terbaca sebagai angka 0 dalam tahun
    # 2O21 → 2021, 2O2 1 → 2021, 2O24 → 2024
    text = re.sub(r'\b2O(\d{2})\b', r'20\1', text)
    text = re.sub(r'\b2O(\d)\s+(\d)\b', r'20\1\2', text)
    text = re.sub(r'\b20\s+(\d{2})\b', r'20\1', text)
    text = re.sub(r'\b2O\s*(\d)\s*(\d)\b', r'20\1\2', text)

    # Nomor yang salah baca: 10q → 104, \4 → 4, 2/ → 24
    text = re.sub(r'(\d+)q\b', r'\g<1>4', text)
    text = re.sub(r'\\(\d+)', r'\1', text)
    text = re.sub(r'(\d+)/\s', r'\1 ', text)

    # ========================================
    # FASE 3: Koreksi kata-kata umum yang salah OCR (case-insensitive)
    # ========================================
    word_fixes = [
        (r'\bMenirnbang\b', 'Menimbang'),
        (r'\bMenimban/\s*g\b', 'Menimbang'),
        (r'\bdalarn\b', 'dalam'),
        (r'\breforrnasi\b', 'reformasi'),
        (r'\bbirolcrasi\b', 'birokrasi'),
        (r'\brang!\(?a\b', 'rangka'),
        (r'\brang!<a\b', 'rangka'),
        (r'\boberdasarkan\b', 'berdasarkan'),
        (r'\b_spertimbangan\b', 'pertimbangan'),
        (r'\bperatutan\b', 'peraturan'),
        (r'\bperubatihan\b', 'perubahan'),
        (r'\bmenetapakan\b', 'menetapkan'),
        (r'\bUndanx\b', 'Undang'),
        (r'\bPasa2l\b', 'Pasal'),
        (r'\bketentlran\b', 'ketentuan'),
        (r'\bpelaksanaart\b', 'pelaksanaan'),
        (r'\bpemerintahan\b', 'pemerintahan'),
        (r'\bpenyelenggaraart\b', 'penyelenggaraan'),
        (r'\bberdasarlcan\b', 'berdasarkan'),
        (r'\bpembangunarr\b', 'pembangunan'),
        (r'\bpernerintah\b', 'pemerintah'),
        (r'\bpendapatan\b', 'pendapatan'),
        (r'\bperaturarr\b', 'peraturan'),
    ]
    for pattern, replacement in word_fixes:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # ========================================
    # FASE 4: Per-line processing
    # ========================================
    lines = text.split("\n")
    cleaned_lines = []

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        if not line:
            cleaned_lines.append("")
            i += 1
            continue

        # 4a. Skip junk lines
        is_junk = False

        junk_patterns = [
            r'^[\W_]+$',                          # Only non-alphanumeric chars
            r'^[\\/]?\s*[a-zA-Z]\s*[\\/]$',       # e.g., "u\fli"
            r'^[\\/]\s*\w*$',                      # Starts with slash
            r'^\w*\s*[\\/]$',                      # Ends with slash
            r'^\(\s*\)\s*$',                       # Empty parenthesis
            r'^[a-zA-Z\d]\s*[\\/]\s*[a-zA-Z\d]$', # Letter slash letter
            r'^[FfrRtT\-!\s]{5,}$',                # Border/dekoratif residual
            r'^r\s+[A-Z]',                         # Line starting with stray 'r'
            r'^\d+\s*$',                           # Just a page number
        ]

        for pattern in junk_patterns:
            if re.match(pattern, line):
                is_junk = True
                break

        # Skip stamp/paraf artifacts: very short random char lines
        if len(line) <= 4 and not line.endswith(".") and not line.endswith(")") and not line.startswith("("):
            if re.match(r'^[a-zA-Z]+$', line):
                if line.lower() not in ["dan", "atau", "yang", "bab", "hak", "pasal", "dari",
                                         "atas", "ini", "itu", "oleh", "demi", "ayat", "pada",
                                         "ke", "di", "se", "pun", "hal", "lain"]:
                    is_junk = True
            elif re.match(r'^[\W_a-zA-Z\d]+$', line) and not re.match(r'^[a-z]\.$', line):
                is_junk = True

        # Footer/header patterns
        if re.match(r'^=\s*\d+\s*=?$', line) or re.match(r'^=\d+[<>]+$', line):
            is_junk = True
        if line.lower() in ["paraf", "salinan", "ttd", "paraf/", "t.", "t,"]:
            is_junk = True

        if is_junk:
            i += 1
            continue

        # 4b. Combine split section lines (Pasal/Ayat/Huruf/BAB)
        if line.lower() == "pasal" and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if next_line.isdigit():
                line = f"Pasal {next_line}"
                i += 1
        elif line.lower() == "ayat" and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if next_line.startswith("(") or next_line.isdigit():
                line = f"Ayat {next_line}"
                i += 1
        elif line.lower() == "huruf" and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if len(next_line) == 1 and next_line.isalpha():
                line = f"huruf {next_line}"
                i += 1
        elif re.match(r'^BAB$', line) and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if re.match(r'^[IVXLCDM]+$', next_line):
                line = f"BAB {next_line}"
                i += 1

        # 4c. Fix Pasal number typos
        line = re.sub(r'Pasal\s+i1\b', 'Pasal 11', line, flags=re.IGNORECASE)
        line = re.sub(r'Pasal\s+l1\b', 'Pasal 11', line, flags=re.IGNORECASE)
        line = re.sub(r'Pasal\s+l\s*(\d+)', r'Pasal \1', line, flags=re.IGNORECASE)
        line = re.sub(r'Pasal\s+(\d+)\s+(\d+)', r'Pasal \1', line)

        cleaned_lines.append(line)
        i += 1

    cleaned_text = "\n".join(cleaned_lines)

    # ========================================
    # FASE 5: Post-processing
    # ========================================
    # Hapus multiple blank lines (lebih dari 2)
    cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
    # Hapus spasi berlebih (tapi pertahankan newline)
    cleaned_text = re.sub(r' {2,}', ' ', cleaned_text)

    return cleaned_text.strip()


def extract_with_pdfplumber(pdf_path: str) -> Optional[str]:
    """
    Ekstrak teks dari PDF menggunakan pdfplumber.
    Lebih akurat untuk dokumen dengan tabel dan layout kompleks.

    Args:
        pdf_path: Path ke file PDF

    Returns:
        Teks hasil ekstraksi, atau None jika gagal
    """
    try:
        full_text = []
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text:
                    full_text.append(page_text)
                else:
                    logger.warning(f"  Halaman {page_num} kosong atau tidak bisa diekstrak")

        if full_text:
            return '\n\n'.join(full_text)
        return None

    except Exception as e:
        logger.error(f"  pdfplumber gagal: {e}")
        return None


def extract_with_pypdf2(pdf_path: str) -> Optional[str]:
    """
    Ekstrak teks dari PDF menggunakan PyPDF2.
    Digunakan sebagai fallback jika pdfplumber gagal.

    Args:
        pdf_path: Path ke file PDF

    Returns:
        Teks hasil ekstraksi, atau None jika gagal
    """
    try:
        reader = PdfReader(pdf_path)
        full_text = []

        for page_num, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()
            if page_text:
                full_text.append(page_text)
            else:
                logger.warning(f"  Halaman {page_num} kosong (PyPDF2)")

        if full_text:
            return '\n\n'.join(full_text)
        return None

    except Exception as e:
        logger.error(f"  PyPDF2 gagal: {e}")
        return None


def extract_text_from_pdf(pdf_path: str) -> Optional[str]:
    """
    Ekstrak teks dari file PDF dengan fallback mechanism.
    Mencoba pdfplumber terlebih dahulu, jika gagal gunakan PyPDF2.

    Args:
        pdf_path: Path ke file PDF

    Returns:
        Teks bersih hasil ekstraksi, atau None jika semua extractor gagal
    """
    logger.info(f"Memproses: {os.path.basename(pdf_path)}")

    # Coba pdfplumber dulu (lebih akurat)
    text = extract_with_pdfplumber(pdf_path)

    # Fallback ke PyPDF2
    if text is None:
        logger.info(f"  Fallback ke PyPDF2...")
        text = extract_with_pypdf2(pdf_path)

    # Bersihkan teks
    if text:
        text = clean_text(text)
        logger.info(f"  Berhasil: {len(text)} karakter diekstrak")
        return text
    else:
        logger.error(f"  GAGAL: Tidak bisa mengekstrak teks dari {os.path.basename(pdf_path)}")
        return None


def extract_metadata_from_filename(filename: str) -> dict:
    """
    Mencoba mengekstrak metadata dasar dari nama file PDF.
    Contoh: "Perda_No_8_Tahun_2011_Pajak_Hotel.pdf"

    Args:
        filename: Nama file PDF (tanpa path)

    Returns:
        Dictionary metadata yang berhasil diekstrak
    """
    metadata = {"filename": filename}

    # Coba ekstrak nomor perda
    nomor_match = re.search(r'(?:No|Nomor)[._\s]*(\d+)', filename, re.IGNORECASE)
    if nomor_match:
        metadata["nomor"] = nomor_match.group(1)

    # Coba ekstrak tahun
    tahun_match = re.search(r'(?:Tahun|Th)[._\s]*(\d{4})', filename, re.IGNORECASE)
    if not tahun_match:
        # Coba cari 4 digit tahun (2000-2030)
        tahun_match = re.search(r'(20[0-3]\d)', filename)
    if tahun_match:
        metadata["tahun"] = int(tahun_match.group(1))

    return metadata


def process_all_pdfs(
    input_dir: str = None,
    output_dir: str = None,
    overwrite: bool = False
) -> dict:
    """
    Memproses semua file PDF dalam direktori input.
    Menyimpan hasil ekstraksi ke direktori output sebagai file .txt.

    Args:
        input_dir: Direktori berisi file PDF (default: DATA_RAW_DIR)
        output_dir: Direktori output untuk file teks (default: DATA_PROCESSED_DIR)
        overwrite: Jika True, akan menimpa file yang sudah ada

    Returns:
        Dictionary statistik pemrosesan
    """
    input_dir = Path(input_dir) if input_dir else DATA_RAW_DIR
    output_dir = Path(output_dir) if output_dir else DATA_PROCESSED_DIR

    # Pastikan direktori output ada
    output_dir.mkdir(parents=True, exist_ok=True)

    # Cari semua file PDF
    pdf_files = sorted(input_dir.glob("*.pdf"))

    if not pdf_files:
        logger.warning(f"Tidak ada file PDF ditemukan di {input_dir}")
        return {"total": 0, "berhasil": 0, "gagal": 0}

    logger.info(f"Ditemukan {len(pdf_files)} file PDF di {input_dir}")
    logger.info("=" * 60)

    stats = {"total": len(pdf_files), "berhasil": 0, "gagal": 0, "dilewati": 0}
    results = []

    for pdf_path in tqdm(pdf_files, desc="Mengekstrak PDF"):
        # Tentukan nama file output
        txt_filename = pdf_path.stem + ".txt"
        txt_path = output_dir / txt_filename

        # Cek apakah sudah diproses
        if txt_path.exists() and not overwrite:
            logger.info(f"Dilewati (sudah ada): {pdf_path.name}")
            stats["dilewati"] += 1
            continue

        # Ekstrak teks
        text = extract_text_from_pdf(str(pdf_path))

        if text:
            # Simpan ke file teks
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(text)
            stats["berhasil"] += 1

            # Kumpulkan metadata dasar
            meta = extract_metadata_from_filename(pdf_path.name)
            meta["char_count"] = len(text)
            meta["txt_file"] = txt_filename
            results.append(meta)
        else:
            stats["gagal"] += 1

    # Laporan
    logger.info("=" * 60)
    logger.info(f"SELESAI - Total: {stats['total']}, "
                f"Berhasil: {stats['berhasil']}, "
                f"Gagal: {stats['gagal']}, "
                f"Dilewati: {stats['dilewati']}")

    return stats


# ============================================
# Jalankan langsung untuk testing
# ============================================
if __name__ == "__main__":
    print("=" * 60)
    print("PDF Extractor - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)

    stats = process_all_pdfs(overwrite=False)

    print(f"\nHasil:")
    print(f"  Total PDF  : {stats['total']}")
    print(f"  Berhasil   : {stats['berhasil']}")
    print(f"  Gagal      : {stats['gagal']}")
    print(f"  Dilewati   : {stats['dilewati']}")
