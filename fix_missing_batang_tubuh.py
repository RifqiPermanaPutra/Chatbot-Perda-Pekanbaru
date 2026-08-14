# -*- coding: utf-8 -*-
"""
Perbaikan data: 13 dari 98 Perda/Perwa di ChromaDB ternyata hanya memiliki chunk
bagian Menimbang/Mengingat/Penjelasan (dari kurasi Excel yang tidak lengkap),
TANPA Batang Tubuh (Pasal-pasal substantif) sama sekali. Ini menyebabkan sistem
tidak bisa menjawab pertanyaan yang jawabannya ada di Batang Tubuh dokumen tsb.

Script ini mengambil isi lengkap dari data/processed/*.txt (hasil ekstraksi PDF
pipeline lama yang lebih lengkap) untuk 10 dari 13 dokumen yang punya padanan
file .txt, memotong hanya bagian setelah "MEMUTUSKAN" (Batang Tubuh), lalu
menambahkannya sebagai chunk baru ke ChromaDB yang sudah ada (tanpa menghapus
data lain).

3 dokumen sisanya (PERDA-9-2021, PERWA-3-2025, PERWA-4-2025) tidak memiliki file
.txt padanan di kedua pipeline sehingga tidak dapat diperbaiki dengan cara ini.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import DATA_PROCESSED_DIR, CHUNK_SIZE, CHUNK_OVERLAP, SEPARATORS
from langchain_text_splitters import RecursiveCharacterTextSplitter

# perda_id -> (nama file .txt, judul yang sudah ada di ChromaDB)
FIXES = {
    "PERDA-2-2022": "PERDA NO 2 TAHUN 2022 TENTANG RETRIBUSI PELAYANAN PERSAMPAHAN, KEBERSIHAN.txt",
    "PERDA-2-2024": "PERDA NO 2 TAHUN 2024 PENYELENGGARAAN ANGKUTAN UMUM MASSAL DI KOTA PEKANBARU.txt",
    "PERDA-3-2024": "PERDA NO 3 TAHUN 2024 PERTANGGUNGJAWABAN PELAKSANAAN APBD TA 2023_compressed_compressed.txt",
    "PERDA-7-2021": "PERDA NO 7 TAHUN 2021 TENTANG PERUBAHAN ATAS PERATURAN DAERAH KOTA PEKANBARU NOMOR 5 TAHUN 2021 TENTANG PERLINDUNGAN MASYARAKAT DARI PENYEBARAN DAN DAMPAK CORONA VIRUS DISEASE.txt",
    "PERDA-1-2020": "PERDA NOMOR 1 TAHUN 2020 TENTANG PERUBATIAN KETIGA ATAS PERATURAN DAERAH KOTA PEKANBARU NOMOR 2 TAHUN 2015 TENTANG PENYERTAAN MODAL DAERAH DAN PENAMBAHAN PENYERTAAN MODAL DAERAH.txt",
    "PERDA-2-2015": "PERDA NOMOR 2 TAHUN 2015 TENTANG PENYERTAAN MODAL DAERAH DAN PENAMBAHAN PENYERTAAN MODAL  DAERAH KEPADA BADAN USAHA MILIK DAERAH DAN BADAN HUKUM LAINNYA.txt",
    "PERDA-5-2020": "PERDA NOMOR 5 TAHUN 2020 TENTANG PERUBAHAN ATAS PERATUTAN DAERAH KOTA PEKANBARU NOMOR 9 TAHUN 2016 TENTANG PEMBENTUKAN DAN SUSUNAN PERANGKAT DAERAH KOTA PEKANBARU.txt",
    "PERDA-6-2020": "PERDA NOMOR 6 TAHUN 2020 TENTANG RENCANA PEMBANGUNAN JANGKA MENENGAH DAERAH TAHUN 2017-2022.txt",
    "PERDA-8-2021": "PERDA NOMOR 8 TAHUN 2021 TENTANG PERUSAHAAN UMUM DAERAH AIR MINUM TIRTA SIAK.txt",
    "PERWA-3-2024": "PERWA NO 3 TAHUN 2024 PERUBAHAN ATAS PERWA NO 46 TAHUN 2023 PENJABARAN APBD KOTA PEKANBARU TAHUN ANGGARAN 2024 (Lengkap).txt",
}

# Info tambahan (jenis, nomor, tahun) untuk metadata, konsisten dgn perda_id
META_INFO = {
    "PERDA-2-2022": ("PERDA", "2", "2022"),
    "PERDA-2-2024": ("PERDA", "2", "2024"),
    "PERDA-3-2024": ("PERDA", "3", "2024"),
    "PERDA-7-2021": ("PERDA", "7", "2021"),
    "PERDA-1-2020": ("PERDA", "1", "2020"),
    "PERDA-2-2015": ("PERDA", "2", "2015"),
    "PERDA-5-2020": ("PERDA", "5", "2020"),
    "PERDA-6-2020": ("PERDA", "6", "2020"),
    "PERDA-8-2021": ("PERDA", "8", "2021"),
    "PERWA-3-2024": ("PERWA", "3", "2024"),
}


def extract_batang_tubuh(full_text: str) -> str:
    """Ambil teks setelah penanda MEMUTUSKAN (Batang Tubuh). Fallback: teks penuh."""
    m = re.search(r"MEMUTUSKAN\s*:?", full_text, flags=re.IGNORECASE)
    if m:
        return full_text[m.end():]
    return full_text


def main():
    import sqlite3

    # Ambil judul asli tiap perda_id dari ChromaDB (biar konsisten dgn data lama)
    conn = sqlite3.connect("chroma_db/chroma.sqlite3")
    judul_map = {}
    for pid in FIXES:
        ids = [r[0] for r in conn.execute(
            "SELECT id FROM embedding_metadata WHERE key='perda_id' AND string_value=?", (pid,)
        ).fetchall()]
        for i in ids:
            j = conn.execute(
                "SELECT string_value FROM embedding_metadata WHERE id=? AND key='judul'", (i,)
            ).fetchone()
            if j:
                judul_map[pid] = j[0]
                break
    conn.close()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=SEPARATORS, length_function=len, is_separator_regex=False,
    )

    new_docs = []
    for pid, fname in FIXES.items():
        fpath = DATA_PROCESSED_DIR / fname
        if not fpath.exists():
            print(f"[SKIP] {pid}: file tidak ditemukan -> {fname}")
            continue
        raw = fpath.read_text(encoding="utf-8")
        batang_tubuh = extract_batang_tubuh(raw)
        if len(batang_tubuh.strip()) < 100:
            print(f"[SKIP] {pid}: Batang Tubuh terlalu pendek/kosong setelah ekstraksi")
            continue

        chunks = splitter.split_text(batang_tubuh)
        jenis, nomor, tahun = META_INFO[pid]
        judul = judul_map.get(pid, fname.replace(".txt", ""))

        for i, chunk_text in enumerate(chunks):
            page_content = f"Judul: {judul} | Bagian: Batang Tubuh (Tambahan)\n{chunk_text}"
            metadata = {
                "perda_id": pid,
                "jenis": jenis,
                "nomor": nomor,
                "tahun": tahun,
                "judul": judul,
                "chunk_type": "Batang Tubuh (Tambahan)",
                "bab": "",
                "pasal": "",
                "ayat": "",
                "source_file": fname,
            }
            new_docs.append({"text": page_content, "metadata": metadata})

        print(f"[OK] {pid}: {len(chunks)} chunk baru dari Batang Tubuh ditambahkan")

    print(f"\nTotal chunk baru yang akan ditambahkan: {len(new_docs)}")

    if not new_docs:
        print("Tidak ada yang perlu ditambahkan. Selesai.")
        return

    # Tambahkan ke ChromaDB yang SUDAH ADA (append, bukan rebuild)
    from src.rag.embeddings import get_embedding_function
    from src.rag.vector_store import get_vector_store
    from langchain_core.documents import Document

    embeddings = get_embedding_function()
    db = get_vector_store(embeddings)

    documents = [Document(page_content=d["text"], metadata=d["metadata"]) for d in new_docs]

    # ChromaDB membatasi ukuran batch upsert (max ~5461). Tambahkan bertahap.
    BATCH = 500
    total = len(documents)
    for start in range(0, total, BATCH):
        batch = documents[start:start + BATCH]
        db.add_documents(batch)
        print(f"  -> batch {start}-{start+len(batch)} / {total} ditambahkan")

    print(f"\n[SELESAI] {total} chunk berhasil ditambahkan ke ChromaDB.")
    print(f"Total chunk ChromaDB sekarang: {db._collection.count()}")


if __name__ == "__main__":
    main()
