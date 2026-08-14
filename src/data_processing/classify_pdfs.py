"""
Auto Classifier & Metadata Builder - Chatbot Perda Kota Pekanbaru
==================================================================
Script untuk membaca seluruh file PDF di data/raw, mengekstrak nomor/tahun/jenis,
serta mengklasifikasikan secara otomatis ke dalam tema/topik/subtopik
berdasarkan nama file. Menghasilkan taxonomy.json dan perda_metadata.json.
"""

import os
import re
import json
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Base directory
BASE_DIR = Path(__file__).parent.parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
METADATA_DIR = BASE_DIR / "data" / "metadata"

def clean_title(filename: str) -> str:
    """
    Membersihkan nama file PDF menjadi judul yang rapi.
    Contoh: "PERDA NO 1 TAHUN 2022 TENTANG PENDIRIAN BUMD.pdf"
    -> "Peraturan Daerah Kota Pekanbaru Nomor 1 Tahun 2022 Tentang Pendirian BUMD"
    """
    name = Path(filename).stem
    # Hapus whitespace berlebih
    name = re.sub(r'\s+', ' ', name).strip()
    
    # Standarisasi PERDA / PERWA / PERWAKO
    name = re.sub(r'^PERDA\b', 'Peraturan Daerah', name, flags=re.IGNORECASE)
    name = re.sub(r'^(PERWA|PERWAKO|PERATURAN WALIKOTA)\b', 'Peraturan Walikota', name, flags=re.IGNORECASE)
    
    # Ganti NO ke Nomor, TAHUN ke Tahun, TTG/TENTANG ke tentang
    name = re.sub(r'\bNO\b', 'Nomor', name, flags=re.IGNORECASE)
    name = re.sub(r'\bTAHUN\b', 'Tahun', name, flags=re.IGNORECASE)
    name = re.sub(r'\b(TTG|TENTANG)\b', 'tentang', name, flags=re.IGNORECASE)
    
    # Kapitalisasi kata kecuali kata hubung
    words = name.split()
    capitalized_words = []
    lowercase_words = {"tentang", "dan", "atau", "di", "ke", "dari", "pada", "dalam", "dengan", "atas", "untuk", "yg", "yang"}
    
    for i, word in enumerate(words):
        # Selalu kapitalisasi kata pertama dan terakhir
        if i == 0 or i == len(words) - 1:
            capitalized_words.append(word.capitalize() if word.lower() not in {"pt.", "apbd", "bumd", "pdrd"} else word.upper())
        elif word.lower() in lowercase_words:
            capitalized_words.append(word.lower())
        elif word.lower() in {"pt.", "apbd", "bumd", "pdrd", "asn", "thr", "kppd", "rth", "amdal", "rtrw", "rdtr", "rtr", "skpp", "uap", "bpr", "spbe"}:
            capitalized_words.append(word.upper())
        else:
            # Tetap pertahankan huruf besar jika aslinya ada (seperti Perseroda)
            if word.istitle() or any(c.isupper() for c in word[1:]):
                capitalized_words.append(word)
            else:
                capitalized_words.append(word.capitalize())
                
    return " ".join(capitalized_words)

def classify_file(filename: str, title: str) -> tuple:
    """
    Mengklasifikasikan file berdasarkan nama file / judul.
    Mengembalikan (Tema, Topik, Subtopik)
    """
    fn_lower = filename.lower()
    title_lower = title.lower()
    
    # 1. Pajak Daerah
    if "pajak" in fn_lower or "pdrd" in fn_lower:
        tema = "Pajak Daerah"
        if "hotel" in fn_lower:
            return tema, "Pajak Hotel", ["Tarif", "Ketentuan", "Wajib Pajak"]
        elif "restoran" in fn_lower:
            return tema, "Pajak Restoran", ["Tarif", "Ketentuan", "Wajib Pajak"]
        elif "hiburan" in fn_lower:
            return tema, "Pajak Hiburan", ["Tarif", "Ketentuan", "Wajib Pajak"]
        elif "reklame" in fn_lower:
            return tema, "Pajak Reklame", ["Tarif", "Pemasangan", "Perizinan"]
        elif "air tanah" in fn_lower:
            return tema, "Pajak Air Tanah", ["Tarif", "Penggunaan Air"]
        elif "bumi dan bangunan" in fn_lower or "pbb" in fn_lower:
            return tema, "Pajak Bumi dan Bangunan", ["Tarif", "Ketentuan PBB"]
        else:
            return tema, "Pajak Daerah Lainnya", ["Ketentuan Umum", "Administrasi Pajak"]
            
    # 2. Retribusi Daerah
    elif "retribusi" in fn_lower:
        tema = "Retribusi Daerah"
        if "parkir" in fn_lower:
            return tema, "Retribusi Parkir", ["Tarif Parkir", "Lokasi Parkir", "Pengelolaan"]
        elif "kesehatan" in fn_lower:
            return tema, "Retribusi Kesehatan", ["Tarif Kesehatan", "Pelayanan Puskesmas/RS"]
        elif "sampah" in fn_lower or "persampahan" in fn_lower or "kebersihan" in fn_lower:
            return tema, "Retribusi Persampahan", ["Tarif Retribusi", "Pengelolaan Sampah"]
        elif "reklame" in fn_lower:
            return tema, "Retribusi Reklame", ["Penyelenggaraan Reklame"]
        elif "bangunan" in fn_lower or "gedung" in fn_lower:
            return tema, "Retribusi Bangunan", ["Persetujuan Bangunan Gedung", "PBG"]
        else:
            return tema, "Retribusi Daerah Lainnya", ["Tarif Jasa Umum", "Tarif Jasa Usaha"]

    # 3. Transportasi dan Perhubungan
    elif "transportasi" in fn_lower or "angkutan" in fn_lower or "perhubungan" in fn_lower or "parkir" in fn_lower:
        tema = "Transportasi dan Perhubungan"
        if "parkir" in fn_lower:
            return tema, "Perparkiran", ["Tata Cara Parkir", "Pengelolaan Parkir"]
        elif "angkutan" in fn_lower or "bus" in fn_lower or "massal" in fn_lower:
            return tema, "Angkutan Umum", ["Angkutan Massal", "Tarif Angkutan"]
        else:
            return tema, "Lalu Lintas dan Jalan", ["Fasilitas Jalan", "Ketentuan Jalan"]

    # 4. Keuangan dan Anggaran Daerah
    elif any(kw in fn_lower for kw in ["apbd", "keuangan", "anggaran", "uang persediaan", "piutang pajak", "belanja hibah", "kredit pemerintah", "pergeseran anggaran", "pertanggungjawaban pelaksanaan", "penjabaran apbd"]):
        tema = "Keuangan dan Anggaran Daerah"
        if "apbd" in fn_lower:
            if "pertanggungjawaban" in fn_lower:
                return tema, "Pertanggungjawaban APBD", ["Laporan Realisasi", "Evaluasi Anggaran"]
            elif "penjabaran" in fn_lower:
                return tema, "Penjabaran APBD", ["Rincian APBD", "Alokasi Belanja"]
            else:
                return tema, "Anggaran Pendapatan Belanja Daerah", ["APBD Induk", "APBD Perubahan"]
        elif "hibah" in fn_lower or "bantuan sosial" in fn_lower:
            return tema, "Belanja Hibah dan Bansos", ["Kriteria Penerima", "Prosedur Hibah"]
        elif "uang persediaan" in fn_lower:
            return tema, "Uang Persediaan", ["Penggunaan UP", "Pertanggungjawaban Bendahara"]
        else:
            return tema, "Pengelolaan Keuangan Daerah", ["Kebijakan Akuntansi", "Kas Daerah"]

    # 5. Kepegawaian dan Organisasi
    elif any(kw in fn_lower for kw in ["asn", "pegawai", "tunjangan", "gaji", "jabatan", "inspektorat", "disiplin", "pemberian thr", "perangkat daerah", "hak keuangan", "tata kerja", "kinerja", "pakaian dinas"]):
        tema = "Kepegawaian dan Organisasi"
        if "tunjangan" in fn_lower or "tambahan penghasilan" in fn_lower or "tpp" in fn_lower:
            return tema, "Tunjangan dan Kesejahteraan", ["Tambahan Penghasilan Pegawai", "Gaji Ketiga Belas"]
        elif "disiplin" in fn_lower or "kinerja" in fn_lower:
            return tema, "Disiplin dan Kinerja ASN", ["Pedoman Disiplin", "Penegakan Aturan"]
        elif "organisasi" in fn_lower or "perangkat daerah" in fn_lower or "tata kerja" in fn_lower or "inspektorat" in fn_lower or "kecamatan" in fn_lower:
            return tema, "Struktur Organisasi", ["Tugas Pokok Fungsi", "Pembentukan Perangkat Daerah"]
        else:
            return tema, "Manajemen ASN", ["Pakaian Dinas", "Kelas Jabatan", "Tenaga Profesional"]

    # 6. Kesehatan dan Sosial
    elif any(kw in fn_lower for kw in ["kesehatan", "sosial", "corona", "covid", "virus", "vaksin", "penyakit", "narkotika", "anak", "perempuan", "imunisasi", "klinik", "puskesmas", "rsd madani", "fakir miskin", "kesejahteraan", "pemakaman", "tuberculosis", "tb"]):
        tema = "Kesehatan dan Sosial"
        if "corona" in fn_lower or "covid" in fn_lower or "virus" in fn_lower:
            return tema, "Penanganan COVID-19", ["Perlindungan Masyarakat", "Protokol Kesehatan", "Pemakaman Jenazah"]
        elif "anak" in fn_lower or "perempuan" in fn_lower:
            return tema, "Perlindungan Anak dan Perempuan", ["Kota Layak Anak", "Kesejahteraan Anak"]
        elif "imunisasi" in fn_lower or "tuberculosis" in fn_lower or "tb" in fn_lower:
            return tema, "Kesehatan Masyarakat", ["Program Imunisasi", "Penanggulangan Penyakit"]
        elif "sosial" in fn_lower or "fakir miskin" in fn_lower or "kesejahteraan sosial" in fn_lower:
            return tema, "Kesejahteraan Sosial", ["Bantuan Sosial", "Penanganan Fakir Miskin"]
        else:
            return tema, "Layanan Kesehatan", ["RSD Madani", "Puskesmas", "Klinik Konsultasi"]

    # 7. Tata Ruang, Bangunan, dan Pertanahan
    elif any(kw in fn_lower for kw in ["tata ruang", "bangunan", "gedung", "rtrw", "rdtr", "rtr", "permukiman", "kumuh", "perumahan", "lahan", "tanah", "pohon"]):
        tema = "Tata Ruang dan Bangunan"
        if "tata ruang" in fn_lower or "rtrw" in fn_lower or "rdtr" in fn_lower or "rtr" in fn_lower:
            return tema, "Rencana Tata Ruang", ["Zonasi", "Tata Guna Lahan"]
        elif "kumuh" in fn_lower or "permukiman" in fn_lower or "perumahan" in fn_lower:
            return tema, "Perumahan dan Pemukiman Kumuh", ["Kualitas Perumahan", "Pencegahan Kumuh"]
        elif "pohon" in fn_lower:
            return tema, "Perlindungan RTH dan Pohon", ["Pengelolaan Pohon", "RTH"]
        else:
            return tema, "Bangunan Gedung dan Pertanahan", ["Persetujuan Bangunan Gedung", "Hak Pengelolaan Lahan"]

    # 8. Lingkungan Hidup dan Kebersihan
    elif any(kw in fn_lower for kw in ["lingkungan", "rth", "air limbah", "limbah", "air minum", "sampah", "plastik"]):
        tema = "Lingkungan Hidup"
        if "sampah" in fn_lower or "plastik" in fn_lower:
            return tema, "Pengelolaan Sampah", ["Sampah Plastik", "Kebersihan Kota"]
        elif "limbah" in fn_lower:
            return tema, "Pengelolaan Air Limbah", ["Limbah Domestik", "UPT Air Limbah"]
        elif "air minum" in fn_lower or "tirta siak" in fn_lower:
            return tema, "Penyediaan Air Minum", ["PDAM Tirta Siak", "Sistem Penyediaan"]
        else:
            return tema, "Pengelolaan Lingkungan", ["AMDAL", "Pengawasan Lingkungan"]

    # 9. Pendidikan dan Kebudayaan
    elif any(kw in fn_lower for kw in ["pendidikan", "diniyah", "sekolah", "kurikulum", "muatan lokal", "peserta didik", "beasiswa"]):
        tema = "Pendidikan dan Kebudayaan"
        if "diniyah" in fn_lower:
            return tema, "Pendidikan Keagamaan", ["Madrasah Diniyah", "Pendidikan Nonformal"]
        elif "beasiswa" in fn_lower:
            return tema, "Beasiswa Pendidikan", ["Syarat Penerimaan", "Beasiswa Prestasi"]
        elif "kurikulum" in fn_lower or "muatan lokal" in fn_lower:
            return tema, "Kurikulum Sekolah", ["Muatan Lokal", "Kurikulum Merdeka"]
        else:
            return tema, "Penyelenggaraan Pendidikan", ["Penerimaan Siswa Baru", "Bantuan Sekolah"]

    # 10. Pariwisata, Ekonomi, dan BUMD
    elif any(kw in fn_lower for kw in ["kepariwisataan", "tourism", "investasi", "investment", "pasar", "swalayan", "toko", "reklame", "bmd", "barang milik daerah", "bumd", "perseroda", "sewa barang", "koperasi"]):
        tema = "Ekonomi dan BUMD"
        if "koperasi" in fn_lower:
            return tema, "Koperasi", ["Koperasi Kelurahan", "Pengawas Koperasi"]
        elif "bumd" in fn_lower or "perseroda" in fn_lower or "pdam" in fn_lower or "bpr" in fn_lower:
            return tema, "Badan Usaha Milik Daerah", ["Penyertaan Modal", "Pendirian BUMD"]
        elif "barang milik daerah" in fn_lower or "bmd" in fn_lower:
            return tema, "Pengelolaan Aset Daerah", ["Inventarisasi BMD", "Sewa Barang Milik Daerah"]
        elif "pasar" in fn_lower or "swalayan" in fn_lower or "toko" in fn_lower:
            return tema, "Perdagangan dan Pasar", ["Pasar Rakyat", "Toko Swalayan"]
        else:
            return tema, "Pariwisata dan Investasi", ["Pariwisata Daerah", "Kemudahan Berusaha"]

    # 11. Administrasi dan Kependudukan
    else:
        tema = "Administrasi Pemerintahan"
        if "kependudukan" in fn_lower or "sipil" in fn_lower:
            return tema, "Administrasi Kependudukan", ["Layanan Kependudukan", "Sipil Online"]
        elif "kerja sama" in fn_lower:
            return tema, "Kerja Sama Daerah", ["Kerja Sama Antar Daerah", "Sinergi Pembangunan"]
        elif "naskah dinas" in fn_lower:
            return tema, "Tata Naskah Dinas", ["Surat Menyurat", "Dokumen Dinas"]
        elif "sistem pemerintahan" in fn_lower or "elektronik" in fn_lower or "spbe" in fn_lower:
            return tema, "Pemerintahan Digital", ["SPBE", "Sistem Informasi"]
        elif "pembangunan jangka" in fn_lower:
            return tema, "Perencanaan Pembangunan", ["RPJPD", "RPJMD"]
        else:
            return tema, "Administrasi Umum", ["Ketentuan Penyelenggaraan", "Aturan Umum"]

def parse_filename(filename: str) -> dict:
    """
    Ekstrak metadata dasar dari nama file PDF.
    """
    meta = {
        "file_pdf": filename,
        "jenis": "Perda" if "PERDA" in filename.upper() else "Perwa"
    }
    
    # Ekstrak nomor
    nomor_match = re.search(r'(?:No|Nomor)[._\s]*(\d+)', filename, re.IGNORECASE)
    if nomor_match:
        meta["nomor"] = nomor_match.group(1)
    else:
        # Coba pola angka mandiri setelah PERDA/PERWA
        nomor_match = re.search(r'(?:PERDA|PERWA|PERWAKO)\s+(?:NOMOR\s+)?(\d+)', filename, re.IGNORECASE)
        if nomor_match:
            meta["nomor"] = nomor_match.group(1)
        else:
            meta["nomor"] = "0"
            
    # Ekstrak tahun
    tahun_match = re.search(r'(?:Tahun|Th)[._\s]*(\d{4})', filename, re.IGNORECASE)
    if not tahun_match:
        # Coba cari 4 digit tahun (2010-2029)
        tahun_match = re.search(r'(20[12]\d)', filename)
    if tahun_match:
        meta["tahun"] = int(tahun_match.group(1))
    else:
        meta["tahun"] = 2026
        
    return meta

def main():
    print("=" * 60)
    print("Auto-Classifier & Metadata Builder")
    print("=" * 60)
    
    if not DATA_RAW_DIR.exists():
        print(f"❌ Folder raw tidak ditemukan: {DATA_RAW_DIR}")
        return
        
    pdf_files = sorted(list(DATA_RAW_DIR.glob("*.pdf")))
    print(f"Ditemukan {len(pdf_files)} file PDF di {DATA_RAW_DIR}")
    
    metadata_entries = []
    taxonomy_dict = {}
    
    for idx, pdf_path in enumerate(pdf_files, start=1):
        filename = pdf_path.name
        
        # Parse basic info
        info = parse_filename(filename)
        
        # Clean title
        title = clean_title(filename)
        
        # Classify
        tema, topik, subtopik = classify_file(filename, title)
        
        # Buat ID unik
        perda_id = f"perda_{idx:03d}"
        
        entry = {
            "id": perda_id,
            "judul": title,
            "nomor": info["nomor"],
            "tahun": info["tahun"],
            "jenis": info["jenis"],
            "tema": tema,
            "topik": topik,
            "subtopik": subtopik,
            "file_pdf": filename,
            "tanggal_penetapan": f"{info['tahun']}-01-01", # Default fallback
            "status": "Berlaku"
        }
        metadata_entries.append(entry)
        
        # Update taxonomy structure
        if tema not in taxonomy_dict:
            taxonomy_dict[tema] = {
                "tema": tema,
                "deskripsi": f"Peraturan terkait {tema.lower()} Kota Pekanbaru",
                "topik_dict": {}
            }
            
        topiks = taxonomy_dict[tema]["topik_dict"]
        if topik not in topiks:
            topiks[topik] = {
                "nama": topik,
                "subtopik": set()
            }
            
        for st in subtopik:
            topiks[topik]["subtopik"].add(st)

    # Convert taxonomy_dict to output format
    taxonomy_list = []
    for tema_key, tema_val in sorted(taxonomy_dict.items()):
        topik_list = []
        for topik_key, topik_val in sorted(tema_val["topik_dict"].items()):
            topik_list.append({
                "nama": topik_val["nama"],
                "subtopik": sorted(list(topik_val["subtopik"]))
            })
        taxonomy_list.append({
            "tema": tema_val["tema"],
            "deskripsi": tema_val["deskripsi"],
            "topik": topik_list
        })
        
    taxonomy_output = {
        "taxonomy": taxonomy_list,
        "_catatan": "Auto-generated taxonomy berdasarkan analisis dokumen perdaaktual."
    }
    
    # Buat direktori metadata jika belum ada
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # Simpan
    with open(METADATA_DIR / "perda_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata_entries, f, ensure_ascii=False, indent=2)
        
    with open(METADATA_DIR / "taxonomy.json", "w", encoding="utf-8") as f:
        json.dump(taxonomy_output, f, ensure_ascii=False, indent=2)
        
    print("\n✅ SELESAI")
    print(f"  Metadata disimpan ke: {METADATA_DIR / 'perda_metadata.json'} ({len(metadata_entries)} entri)")
    print(f"  Taxonomy disimpan ke: {METADATA_DIR / 'taxonomy.json'} ({len(taxonomy_list)} tema)")
    
    # Cetak statistik
    from collections import Counter
    tema_counts = Counter(e["tema"] for e in metadata_entries)
    print("\nStatistik Tema:")
    for t, count in tema_counts.most_common():
        print(f"  - {t}: {count} file")

if __name__ == "__main__":
    main()
