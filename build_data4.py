# -*- coding: utf-8 -*-
"""
Ekstraksi + chunking otomatis PDF yang BELUM terkurasi manual ke DATA 4.xlsx.
================================================================================
Untuk setiap PDF di data/raw (+ data/raw/Data) yang perda_id-nya belum ada di
ChromaDB dan teksnya bisa diekstrak, teks diambil (PyMuPDF), lalu distrukturkan
mengikuti skema data kurasi yang sudah ada:
  - bagian sebelum "MEMUTUSKAN"  -> chunk_type Menimbang/Mengingat
  - bagian setelah "MEMUTUSKAN"  -> chunk_type Batang Tubuh, disegmentasi per
    Pasal (dengan pelacakan BAB), dipecah maksimum CHUNK_SIZE karakter.
Hasil ditulis ke data/raw/curated/DATA 4.xlsx dengan kolom:
  no_perda, tahun_perda, jenis, judul, chunk_type, bab, pasal, isi
sehingga ikut terbaca oleh xlsx_loader saat ingest_curated.py dijalankan.
"""
import glob
import os
import re
import sqlite3
import sys
from pathlib import Path

import fitz  # PyMuPDF
import openpyxl

sys.path.insert(0, str(Path(__file__).parent))
os.chdir(Path(__file__).parent)
from config import CHUNK_SIZE, CHUNK_OVERLAP, SEPARATORS, DATA_RAW_DIR
from langchain_text_splitters import RecursiveCharacterTextSplitter

CURATED = DATA_RAW_DIR / "curated"
PASAL_RE = re.compile(r"^\s*Pasal\s+(\d+[A-Za-z]?)\s*$", re.MULTILINE)
BAB_RE = re.compile(r"^\s*(BAB\s+[IVXLC]+[A-Za-z]?)\b", re.MULTILINE)


def parse_id(fn):
    up = fn.upper()
    m = re.search(r"(PERDA|PERWA)\s*(?:NO(?:MOR)?\.?\s*)?(\d+)\s*TAHUN\s*(\d{4})", up)
    if not m:
        m = re.search(r"(PERDA|PERWA)\s*(?:NO(?:MOR)?\.?\s*)?(\d+).*?(\d{4})", up)
    if not m:
        return None
    return m.group(1), str(int(m.group(2))), m.group(3)


def extract_judul(fn):
    """Ambil bagian judul setelah 'TENTANG' / setelah nomor-tahun dari nama file."""
    name = re.sub(r"\.pdf$", "", fn, flags=re.IGNORECASE)
    m = re.search(r"\bTENTANG\b(.+)", name, flags=re.IGNORECASE)
    if m:
        judul = m.group(1)
    else:
        judul = re.sub(r"^.*?TAHUN\s*\d{4}\s*", "", name, flags=re.IGNORECASE)
    judul = re.sub(r"[_]+", " ", judul)
    judul = re.sub(r"\s+", " ", judul).strip(" -")
    return judul.upper()[:200] or name.upper()[:200]


def segment_by_pasal(text):
    lines = text.split("\n")
    segs, cur_bab, cur_pasal, buf = [], "", "", []

    def flush():
        body = "\n".join(buf).strip()
        if body:
            segs.append((cur_bab, cur_pasal, body))

    for line in lines:
        pm, bm = PASAL_RE.match(line), BAB_RE.match(line)
        if pm:
            flush(); buf = []; cur_pasal = pm.group(1)
        elif bm:
            flush(); buf = []; cur_bab = bm.group(1).strip(); cur_pasal = ""
        else:
            buf.append(line)
    flush()
    return segs


def main():
    # perda_id yang sudah ada di ChromaDB
    conn = sqlite3.connect("chroma_db/chroma.sqlite3")
    ingested = set()
    for (v,) in conn.execute("SELECT DISTINCT string_value FROM embedding_metadata WHERE key='perda_id'"):
        m = re.match(r"(PERDA|PERWA)-0*(\d+)-(\d{4})", v or "")
        if m:
            ingested.add((m.group(1), str(int(m.group(2))), m.group(3)))
    conn.close()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=SEPARATORS, length_function=len, is_separator_regex=False,
    )

    pdfs = glob.glob(str(DATA_RAW_DIR / "*.pdf")) + glob.glob(str(DATA_RAW_DIR / "Data" / "*.pdf"))
    rows = [["no_perda", "tahun_perda", "jenis", "judul", "chunk_type", "bab", "pasal", "isi"]]
    seen, added_docs, skip_ing, skip_scan, skip_parse = set(), 0, 0, 0, 0

    for path in sorted(pdfs):
        fn = os.path.basename(path)
        pid = parse_id(fn)
        if pid is None:
            skip_parse += 1
            continue
        if pid in ingested:
            skip_ing += 1
            continue
        if pid in seen:
            continue  # duplikat file utk perda sama
        seen.add(pid)

        jenis, nomor, tahun = pid
        try:
            d = fitz.open(path)
            full = "\n".join(p.get_text() for p in d)
            npg = len(d)
            d.close()
        except Exception:
            skip_scan += 1
            continue
        if len(full) < npg * 100:  # scan/kosong
            skip_scan += 1
            continue

        judul = extract_judul(fn)
        m = re.search(r"MEMUTUSKAN\s*:?", full, flags=re.IGNORECASE)
        pembukaan = full[:m.start()] if m else ""
        batang = full[m.end():] if m else full

        n_rows = 0
        # Pembukaan (Menimbang/Mengingat) — satu-dua chunk ringkas
        pemb = re.sub(r"\s+\n", "\n", pembukaan).strip()
        if len(pemb) > 80:
            for piece in splitter.split_text(pemb):
                piece = piece.strip()
                if len(piece) > 40:
                    rows.append([nomor, tahun, jenis, judul, "Menimbang", None, None, piece])
                    n_rows += 1
        # Batang Tubuh per pasal
        for bab, pasal, body in segment_by_pasal(batang):
            pieces = splitter.split_text(body) if len(body) > CHUNK_SIZE else [body]
            for piece in pieces:
                piece = piece.strip()
                if len(piece) > 40:
                    rows.append([nomor, tahun, jenis, judul, "Batang Tubuh",
                                 bab or None, pasal or None, piece])
                    n_rows += 1

        if n_rows > 0:
            added_docs += 1
            print(f"  [OK] {jenis}-{nomor}-{tahun}: {n_rows} baris | {judul[:50]}")

    # tulis DATA 4.xlsx
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    for r in rows:
        ws.append(r)
    out = CURATED / "DATA 4.xlsx"
    wb.save(out)
    print(f"\n=== SELESAI ===")
    print(f"Dokumen baru ditambahkan : {added_docs}")
    print(f"Total baris (chunk)      : {len(rows) - 1}")
    print(f"Dilewati (sudah ada)     : {skip_ing}")
    print(f"Dilewati (scan/kosong)   : {skip_scan}")
    print(f"Dilewati (nama tak jelas): {skip_parse}")
    print(f"Disimpan ke              : {out}")


if __name__ == "__main__":
    main()
