# -*- coding: utf-8 -*-
"""
Perbaikan SUMBER data kurasi (bukan tempelan ChromaDB):
Menuliskan baris "Batang Tubuh" yang hilang langsung ke file Excel kurasi
(data/raw/curated/DATA 1.xlsx / DATA 2.xlsx / DATA 3.xlsx) untuk 11 dokumen
yang di Excel-nya hanya berisi Menimbang/Mengingat/Penjelasan.

Sumber teks: data/processed/*.txt (hasil ekstraksi pdfplumber pipeline lama
yang lengkap). Bagian setelah "MEMUTUSKAN" ditandai sebagai Batang Tubuh,
disegmentasi per Pasal (dengan pelacakan BAB), lalu segmen yang lebih panjang
dari CHUNK_SIZE dipecah dengan RecursiveCharacterTextSplitter yang sama
dengan pipeline — karena ingest_curated.py memetakan 1 baris Excel = 1 chunk
ChromaDB tanpa re-chunking.

Setelah script ini, jalankan:  python ingest_curated.py  untuk rebuild bersih.

Catatan: PERDA-9-2021, PERWA-3-2025, PERWA-4-2025 tidak dapat diperbaiki
(PDF scan/gambar, OCR gagal) — didokumentasikan sebagai keterbatasan.
"""
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import DATA_PROCESSED_DIR, DATA_RAW_DIR, CHUNK_SIZE, CHUNK_OVERLAP, SEPARATORS
from langchain_text_splitters import RecursiveCharacterTextSplitter
import openpyxl

CURATED_DIR = DATA_RAW_DIR / "curated"

# perda_id -> (file xlsx target, nama file .txt sumber)
# Target xlsx mengikuti lokasi baris-baris lama dokumen yang sama
# (DATA 1 = PERDA, DATA 2 = PERWA no besar, DATA 3 = PERWA no kecil).
FIXES = {
    "PERDA-2-2022":  ("DATA 1.xlsx", "PERDA NO 2 TAHUN 2022 TENTANG RETRIBUSI PELAYANAN PERSAMPAHAN, KEBERSIHAN.txt"),
    "PERDA-2-2024":  ("DATA 1.xlsx", "PERDA NO 2 TAHUN 2024 PENYELENGGARAAN ANGKUTAN UMUM MASSAL DI KOTA PEKANBARU.txt"),
    "PERDA-3-2024":  ("DATA 1.xlsx", "PERDA NO 3 TAHUN 2024 PERTANGGUNGJAWABAN PELAKSANAAN APBD TA 2023_compressed_compressed.txt"),
    "PERDA-7-2021":  ("DATA 1.xlsx", "PERDA NO 7 TAHUN 2021 TENTANG PERUBAHAN ATAS PERATURAN DAERAH KOTA PEKANBARU NOMOR 5 TAHUN 2021 TENTANG PERLINDUNGAN MASYARAKAT DARI PENYEBARAN DAN DAMPAK CORONA VIRUS DISEASE.txt"),
    "PERDA-1-2020":  ("DATA 1.xlsx", "PERDA NOMOR 1 TAHUN 2020 TENTANG PERUBATIAN KETIGA ATAS PERATURAN DAERAH KOTA PEKANBARU NOMOR 2 TAHUN 2015 TENTANG PENYERTAAN MODAL DAERAH DAN PENAMBAHAN PENYERTAAN MODAL DAERAH.txt"),
    "PERDA-2-2015":  ("DATA 1.xlsx", "PERDA NOMOR 2 TAHUN 2015 TENTANG PENYERTAAN MODAL DAERAH DAN PENAMBAHAN PENYERTAAN MODAL  DAERAH KEPADA BADAN USAHA MILIK DAERAH DAN BADAN HUKUM LAINNYA.txt"),
    "PERDA-5-2020":  ("DATA 1.xlsx", "PERDA NOMOR 5 TAHUN 2020 TENTANG PERUBAHAN ATAS PERATUTAN DAERAH KOTA PEKANBARU NOMOR 9 TAHUN 2016 TENTANG PEMBENTUKAN DAN SUSUNAN PERANGKAT DAERAH KOTA PEKANBARU.txt"),
    "PERDA-6-2020":  ("DATA 1.xlsx", "PERDA NOMOR 6 TAHUN 2020 TENTANG RENCANA PEMBANGUNAN JANGKA MENENGAH DAERAH TAHUN 2017-2022.txt"),
    "PERDA-8-2021":  ("DATA 1.xlsx", "PERDA NOMOR 8 TAHUN 2021 TENTANG PERUSAHAAN UMUM DAERAH AIR MINUM TIRTA SIAK.txt"),
    "PERWA-3-2024":  ("DATA 3.xlsx", "PERWA NO 3 TAHUN 2024 PERUBAHAN ATAS PERWA NO 46 TAHUN 2023 PENJABARAN APBD KOTA PEKANBARU TAHUN ANGGARAN 2024 (Lengkap).txt"),
    "PERWA-31-2022": ("DATA 2.xlsx", "PERWA NO 31 TAHUN 2022 TENTANG RENCANA PEMBANGUNAN DAERAH TAHUN 2023-2026.txt"),
}

JENIS_BY_FILE = {"DATA 1.xlsx": "PERDA", "DATA 2.xlsx": "PERWA", "DATA 3.xlsx": "PERWA"}

PASAL_RE = re.compile(r"^\s*Pasal\s+(\d+[A-Za-z]?)\s*$", re.MULTILINE)
BAB_RE = re.compile(r"^\s*(BAB\s+[IVXLC]+[A-Z]?)\s*$", re.MULTILINE)


def extract_batang_tubuh(full_text: str) -> str:
    m = re.search(r"MEMUTUSKAN\s*:?", full_text, flags=re.IGNORECASE)
    return full_text[m.end():] if m else full_text


def segment_by_pasal(text: str):
    """
    Kembalikan list (bab, pasal, isi) dengan pelacakan heading BAB dan Pasal.
    Teks sebelum Pasal pertama (Menetapkan, judul BAB I) ikut segmen pertama
    dengan pasal kosong.
    """
    lines = text.split("\n")
    segments = []
    cur_bab, cur_pasal, buf = "", "", []

    def flush():
        body = "\n".join(buf).strip()
        if body:
            segments.append((cur_bab, cur_pasal, body))

    for line in lines:
        pasal_m = PASAL_RE.match(line)
        bab_m = BAB_RE.match(line)
        if pasal_m:
            flush()
            buf = []
            cur_pasal = pasal_m.group(1)
        elif bab_m:
            flush()
            buf = []
            cur_bab = bab_m.group(1)
            cur_pasal = ""
        else:
            buf.append(line)
    flush()
    return segments


def main():
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=SEPARATORS, length_function=len, is_separator_regex=False,
    )

    # 1) Backup file Excel
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = CURATED_DIR / f"backup_before_batang_tubuh_{stamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for fname in JENIS_BY_FILE:
        src = CURATED_DIR / fname
        if src.exists():
            shutil.copy2(src, backup_dir / fname)
    print(f"[BACKUP] Excel di-backup ke: {backup_dir}")

    # 2) Kelompokkan pekerjaan per file xlsx
    by_file = {}
    for pid, (xlsx, txt) in FIXES.items():
        by_file.setdefault(xlsx, []).append((pid, txt))

    total_rows_all = 0
    for xlsx_name, entries in by_file.items():
        fpath = CURATED_DIR / xlsx_name
        jenis = JENIS_BY_FILE[xlsx_name]
        wb = openpyxl.load_workbook(fpath)
        ws = wb.active

        headers = [str(c.value).strip().lower() if c.value else None for c in ws[1]]
        idx = {name: headers.index(name) for name in
               ("no_perda", "tahun_perda", "judul", "chunk_type", "bab", "pasal", "ayat", "isi")
               if name in headers}
        missing = {"no_perda", "tahun_perda", "isi"} - set(idx)
        if missing:
            print(f"[ERROR] {xlsx_name}: kolom wajib hilang: {missing}")
            continue
        ncols = ws.max_column

        # Ambil nilai sel no_perda/tahun/judul persis dari baris lama tiap dokumen,
        # supaya perda_id hasil loader identik dengan data lama.
        ref_vals = {}
        for row in ws.iter_rows(min_row=2, values_only=True):
            no_v = row[idx["no_perda"]]
            th_v = row[idx["tahun_perda"]]
            if no_v is None or th_v is None:
                continue
            no_clean = re.sub(r"\.0$", "", str(no_v).strip())
            th_clean = str(th_v).strip()
            th_m = re.search(r"(20\d{2})", th_clean)
            th_clean = th_m.group(1) if th_m else re.sub(r"\.0$", "", th_clean)
            pid = f"{jenis}-{no_clean}-{th_clean}"
            if pid not in ref_vals:
                judul_v = row[idx["judul"]] if "judul" in idx else None
                ref_vals[pid] = (no_v, th_v, judul_v)

        for pid, txt_name in entries:
            if pid not in ref_vals:
                print(f"[SKIP] {pid}: tidak ditemukan baris lama di {xlsx_name}")
                continue
            txt_path = DATA_PROCESSED_DIR / txt_name
            if not txt_path.exists():
                print(f"[SKIP] {pid}: file txt tidak ada -> {txt_name}")
                continue

            batang = extract_batang_tubuh(txt_path.read_text(encoding="utf-8"))
            if len(batang.strip()) < 100:
                print(f"[SKIP] {pid}: Batang Tubuh kosong/terlalu pendek")
                continue

            no_v, th_v, judul_v = ref_vals[pid]
            n_rows = 0
            for bab, pasal, body in segment_by_pasal(batang):
                pieces = splitter.split_text(body) if len(body) > CHUNK_SIZE else [body]
                for piece in pieces:
                    piece = piece.strip()
                    if not piece:
                        continue
                    new_row = [None] * ncols
                    new_row[idx["no_perda"]] = no_v
                    new_row[idx["tahun_perda"]] = th_v
                    if "judul" in idx:
                        new_row[idx["judul"]] = judul_v
                    if "chunk_type" in idx:
                        new_row[idx["chunk_type"]] = "Batang Tubuh"
                    if "bab" in idx:
                        new_row[idx["bab"]] = bab or None
                    if "pasal" in idx:
                        new_row[idx["pasal"]] = pasal or None
                    new_row[idx["isi"]] = piece
                    ws.append(new_row)
                    n_rows += 1
            total_rows_all += n_rows
            print(f"[OK] {pid}: {n_rows} baris Batang Tubuh ditambahkan ke {xlsx_name}")

        wb.save(fpath)
        print(f"[SAVE] {xlsx_name} disimpan (total baris sheet: {ws.max_row})")

    print(f"\n[SELESAI] Total {total_rows_all} baris Batang Tubuh ditulis ke Excel.")
    print("Lanjutkan dengan: python ingest_curated.py  (rebuild ChromaDB bersih)")


if __name__ == "__main__":
    main()
