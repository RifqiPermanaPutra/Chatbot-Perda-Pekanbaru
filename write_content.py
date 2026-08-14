# -*- coding: utf-8 -*-
"""Menyusun seluruh konten Bab IV dan Bab V, lalu menulis XML gabungan ke file."""
import build_bab45 as g

parts = []

# ============================================================
# BAB IV — HASIL DAN PEMBAHASAN
# ============================================================
parts.append(g.heading1("BAB IV", "HASIL DAN PEMBAHASAN"))

parts.append(g.para(
    "Bab ini menyajikan hasil implementasi sistem chatbot layanan informasi Peraturan "
    "Daerah (Perda) Kota Pekanbaru sebagaimana telah dirancang pada Bab III, mencakup "
    "hasil setiap tahapan penelitian, pengujian fungsional sistem, serta hasil evaluasi "
    "kuantitatif menggunakan framework Retrieval-Augmented Generation Assessment (RAGAS). "
    "Seluruh hasil yang disajikan merupakan hasil pengujian langsung terhadap sistem yang "
    "telah diimplementasikan dan dijalankan pada lingkungan penelitian."
))

# ---------------- 4.1 Implementasi Sistem ----------------
parts.append(g.heading2("4.1 Implementasi Sistem"))
parts.append(g.para(
    "Implementasi sistem mengikuti delapan tahapan yang telah dipaparkan pada sub-bab "
    "3.3, mulai dari pengumpulan dokumen hingga evaluasi RAGAS. Sub-bab berikut menguraikan "
    "hasil konkret dari setiap tahapan tersebut."
))

# 4.1.1
parts.append(g.heading3("4.1.1 Hasil Ekstraksi dan Pra-pemrosesan Dokumen"))
parts.append(g.para(
    "Dari 177 berkas PDF Peraturan Daerah dan Peraturan Walikota yang dikumpulkan dari "
    "portal JDIH Kota Pekanbaru, setelah melalui tahap kurasi kualitas (penghapusan berkas "
    "duplikat, berkas rusak, dan berkas dengan hasil pemindaian yang tidak dapat dibaca "
    "secara terprogram), diperoleh 168 dokumen yang layak digunakan sebagai korpus utama "
    "sistem, terdiri atas 38 dokumen Peraturan Daerah (Perda) dan 130 dokumen Peraturan "
    "Walikota (Perwa). Seluruh dokumen ini kemudian diekstraksi teksnya menggunakan pustaka "
    "pdfplumber, dengan PyPDF2 sebagai mekanisme cadangan apabila proses ekstraksi utama gagal."
))
parts.append(g.para(
    "Pada sejumlah dokumen lama (sebagian besar diterbitkan sebelum tahun 2022) yang "
    "merupakan hasil pemindaian kualitas rendah, ditemukan sejumlah kesalahan optical "
    "character recognition (OCR) berupa kesalahan pengenalan karakter, misalnya kata "
    "“Indonesia” yang terbaca sebagai “lndonesia” atau angka “0” yang terbaca sebagai huruf "
    "“O”. Kesalahan semacam ini merupakan salah satu keterbatasan penelitian yang dibahas "
    "lebih lanjut pada sub-bab 4.5."
))

# 4.1.2
parts.append(g.heading3("4.1.2 Hasil Klasifikasi Tematik dan Taksonomi"))
parts.append(g.para(
    "Seluruh 168 dokumen diklasifikasikan secara semi-otomatis ke dalam struktur ontologi "
    "tematik tiga tingkat, yaitu Tema → Topik → Subtopik, yang kemudian disimpan dalam "
    "berkas taxonomy.json (struktur taksonomi) dan perda_metadata.json (metadata per "
    "dokumen). Hasil klasifikasi menghasilkan 11 Tema utama dengan distribusi dokumen "
    "sebagaimana disajikan pada Tabel 4.1."
))
parts.append(g.table(
    headers=["No", "Tema Utama", "Jumlah Topik", "Jumlah Perda/Perwa"],
    rows=[
        ["1", "Administrasi Pemerintahan", "4", "45"],
        ["2", "Keuangan dan Anggaran Daerah", "5", "24"],
        ["3", "Kesehatan dan Sosial", "5", "17"],
        ["4", "Lingkungan Hidup", "4", "17"],
        ["5", "Tata Ruang dan Bangunan", "4", "16"],
        ["6", "Kepegawaian dan Organisasi", "4", "15"],
        ["7", "Ekonomi dan BUMD", "4", "9"],
        ["8", "Pajak Daerah", "4", "9"],
        ["9", "Pendidikan dan Kebudayaan", "4", "6"],
        ["10", "Retribusi Daerah", "5", "5"],
        ["11", "Transportasi dan Perhubungan", "3", "5"],
    ],
    col_widths=[600, 4200, 1600, 2104],
))
parts.append(g.caption("Tabel 4.1 Distribusi Dokumen Perda/Perwa per Tema Utama"))
parts.append(g.para(
    "Struktur ontologi ini menjadi dasar komputasional bagi komponen Knowledge Graph, "
    "yaitu setiap node Perda dihubungkan dengan satu node Tema, satu node Topik, dan satu "
    "atau lebih node Subtopik melalui relasi TERMASUK_TEMA, TERMASUK_TOPIK, dan "
    "TERMASUK_SUBTOPIK. Model ontologi ini secara langsung menjawab Rumusan Masalah 2 "
    "penelitian ini, yaitu pemodelan struktur hierarki dokumen Perda ke dalam bentuk yang "
    "dapat dibaca secara komputasional oleh Knowledge Graph."
))

# 4.1.3 - HONEST about Neo4j fallback
parts.append(g.heading3("4.1.3 Konstruksi Knowledge Graph dan Mekanisme Cadangan (Local Graph)"))
parts.append(g.para(
    "Struktur taksonomi pada sub-bab 4.1.2 diimplementasikan ke dalam basis data graf "
    "Neo4j melalui skrip build_graph.py, yang menjalankan kueri Cypher untuk membangun "
    "node Tema, Topik, Subtopik, dan Perda beserta relasinya. Pada tahap pengujian sistem "
    "yang dilaporkan pada bab ini, layanan Neo4j tidak dijalankan sebagai server aktif "
    "karena keterbatasan sumber daya komputasi lokal. Untuk memastikan arsitektur "
    "Graph-Augmented RAG tetap dapat diuji secara utuh, sistem dilengkapi dengan mekanisme "
    "cadangan (fallback) berupa Local Graph, yaitu modul yang membangun struktur graf yang "
    "identik secara logis (in-memory) langsung dari berkas taxonomy.json dan "
    "perda_metadata.json, tanpa memerlukan server basis data graf eksternal."
))
parts.append(g.para(
    "Local Graph menghasilkan keluaran dengan format perda_id yang identik dengan yang "
    "dihasilkan oleh Neo4j (misalnya PERDA-7-2024), sehingga kompatibel penuh dengan "
    "tahap Stage 2 (ChromaDB) tanpa perubahan logika. Mekanisme pemilihan sumber Stage 1 "
    "bersifat otomatis: sistem akan mencoba tersambung ke Neo4j terlebih dahulu, dan hanya "
    "beralih ke Local Graph apabila koneksi tersebut gagal. Dengan demikian, hasil "
    "pengujian retrieval dan evaluasi RAGAS pada bab ini secara valid merepresentasikan "
    "perilaku arsitektur Graph-Augmented RAG yang diusulkan, walaupun eksekusi Stage 1 "
    "pada saat pengujian dilakukan oleh Local Graph, bukan instans Neo4j yang berjalan "
    "sebagai server terpisah. Untuk lingkungan produksi, disarankan menjalankan Neo4j "
    "sebagai layanan aktif sebagaimana dijabarkan pada sub-bab 5.2 (Saran)."
))

# 4.1.4
parts.append(g.heading3("4.1.4 Hasil Chunking dan Pembangunan Basis Data Vektor"))
parts.append(g.para(
    "Ke-168 dokumen dipecah menggunakan pendekatan Structural Chunking sebagaimana "
    "dijelaskan pada sub-bab 2.4, menghasilkan total 6.728 potongan teks (chunk) yang "
    "kemudian disimpan ke dalam basis data vektor ChromaDB. Setiap chunk memiliki metadata "
    "berupa perda_id, judul, jenis (Perda/Perwa), nomor, tahun, bab, pasal, dan ayat, yang "
    "memungkinkan sistem menyertakan rujukan pasal yang presisi pada setiap jawaban yang "
    "dihasilkan."
))
parts.append(g.para(
    "Pada tahap awal implementasi, fungsi embedding yang digunakan adalah model "
    "all-MiniLM-L6-v2 yang dilatih terutama pada korpus berbahasa Inggris. Hasil pengujian "
    "awal menunjukkan bahwa skor kemiripan semantik (cosine similarity) antara kueri "
    "berbahasa Indonesia dan potongan dokumen hukum berbahasa Indonesia berada pada "
    "rentang yang kurang optimal. Berdasarkan temuan tersebut, model embedding diganti "
    "menjadi paraphrase-multilingual-MiniLM-L12-v2 yang mendukung Bahasa Indonesia, dan "
    "seluruh 6.728 chunk diindeks ulang (reindex) menggunakan model baru tersebut. Kedua "
    "model menghasilkan representasi vektor berdimensi 384, sehingga proses penggantian "
    "tidak memerlukan perubahan struktur basis data, hanya proses embedding ulang."
))

# 4.1.5
parts.append(g.heading3("4.1.5 Hasil Implementasi Two-Stage Retrieval"))
parts.append(g.para(
    "Mekanisme retrieval dua tahap diimplementasikan pada modul src/rag/retriever.py. "
    "Pada Stage 1, sistem mengekstraksi kata kunci dari kueri pengguna (setelah penyaringan "
    "stop word) dan mencocokkannya dengan node judul, tema, topik, dan subtopik pada graf. "
    "Hasil pencocokan kemudian diberi peringkat (ranking) berdasarkan bobot kekhususan "
    "field (subtopik dan judul diberi bobot tertinggi, tema diberi bobot terendah) dan "
    "dibatasi maksimal 8 Perda teratas (top-K), untuk mencegah kata kunci yang terlalu "
    "umum (misalnya “diatur” atau “pelayanan”) menghasilkan filter yang terlalu longgar. "
    "Daftar perda_id hasil Stage 1 selanjutnya digunakan sebagai filter metadata pada "
    "pencarian kemiripan semantik di ChromaDB (Stage 2), sehingga ruang pencarian LLM "
    "dibatasi secara ketat hanya pada dokumen-dokumen yang relevan secara tematik."
))
parts.append(g.para(
    "Skor relevansi yang ditampilkan pada antarmuka pengguna dihitung secara langsung "
    "sebagai cosine similarity riil antara vektor kueri dan vektor setiap chunk hasil "
    "pencarian (bukan estimasi), sehingga nilai yang ditampilkan kepada pengguna secara "
    "akurat merepresentasikan tingkat kemiripan semantik yang sesungguhnya."
))
parts.append(g.para(
    "Untuk menguji fungsi Stage 1 dan Stage 2 secara terpisah, dilakukan pengujian black-box "
    "terhadap empat kueri representatif lintas topik. Hasil pengujian disajikan pada Tabel 4.2."
))
parts.append(g.table(
    headers=["Kueri Uji", "Jumlah Perda\nStage 1", "Jumlah Chunk\nStage 2", "Skor Kemiripan\nTeratas", "Perda Teratas"],
    rows=[
        ["Bagaimana pajak dan retribusi diatur?", "8", "5", "0.7310", "PERWA-7/2024 (NPWPD)"],
        ["Apa aturan kawasan tanpa rokok di Pekanbaru?", "4", "5", "0.6978", "PERDA-7/2024 (KTR)"],
        ["Berapa tarif retribusi sampah rumah tangga?", "8", "5", "0.6291", "PERDA-8/2014 (Sampah)"],
        ["Bagaimana pengelolaan air limbah domestik?", "8", "5", "0.7931", "PERDA-5/2023 (Air Limbah)"],
    ],
    col_widths=[3600, 1400, 1400, 1400, 1704],
))
parts.append(g.caption("Tabel 4.2 Hasil Pengujian Fungsional Two-Stage Retrieval"))
parts.append(g.para(
    "Dari keempat kueri uji, sistem secara konsisten berhasil menemukan Perda/Perwa yang "
    "secara substantif memang mengatur topik yang ditanyakan sebagai hasil dengan skor "
    "kemiripan tertinggi, menunjukkan bahwa mekanisme filtering tematik Stage 1 secara "
    "efektif mempersempit ruang pencarian ke arah dokumen yang relevan sebelum pencarian "
    "semantik pada Stage 2 dilakukan."
))

# 4.1.6
parts.append(g.heading3("4.1.6 Perancangan Prompt dan Model Generatif"))
parts.append(g.para(
    "Model generatif yang digunakan pada implementasi akhir adalah NVIDIA "
    "llama-3.3-nemotron-super-49b-v1, diakses melalui NVIDIA AI Endpoints. Pemilihan "
    "model ini didasarkan pada pertimbangan keseimbangan antara kecepatan respons "
    "(rata-rata di bawah dua detik untuk satu kueri non-evaluasi) dan kualitas penalaran "
    "yang memadai untuk menyusun jawaban hukum yang terstruktur dan disertai sitasi pasal. "
    "System prompt dirancang secara eksplisit untuk mewajibkan model: (1) menggunakan "
    "dokumen referensi hasil retrieval sebagai landasan utama jawaban, (2) menyebutkan "
    "nomor Perda/Perwa, pasal, dan ayat yang menjadi rujukan, (3) menyatakan secara jujur "
    "apabila informasi tidak tersedia dalam basis data, dan (4) tidak mengarang fakta "
    "hukum spesifik seperti nomor pasal atau besaran denda yang tidak terdapat pada "
    "dokumen hasil retrieval."
))

# 4.1.7
parts.append(g.heading3("4.1.7 Antarmuka Pengguna Berbasis Web"))
parts.append(g.para(
    "Antarmuka pengguna dikembangkan menggunakan framework Streamlit dengan tata letak "
    "dua kolom (chat utama dan panel sumber dokumen), dilengkapi riwayat percakapan yang "
    "tersimpan pada basis data SQLite. Desain visual menggunakan pendekatan glassmorphism "
    "(efek kaca buram/frosted-glass) dengan latar gradien lembut, sebagaimana ditunjukkan "
    "pada Gambar 4.1."
))
parts.append(g.image_paragraph("rId12", 5486400, 3810000, 101, "landing_screenshot.png",
                                "Tampilan halaman awal chatbot Perda AI"))
parts.append(g.caption("Gambar 4.1 Tampilan Antarmuka Awal Chatbot Perda AI"))
parts.append(g.para(
    "Gambar 4.2 menunjukkan contoh interaksi nyata antara pengguna dan sistem untuk kueri "
    "“Berapa sanksi denda bagi orang yang merokok di Kawasan Tanpa Rokok?”. Sistem "
    "berhasil memberikan jawaban yang terstruktur, menyertakan rujukan pasal yang presisi "
    "(Pasal 23, BAB VIII Ketentuan Pidana, Peraturan Daerah Nomor 7 Tahun 2024), serta "
    "menampilkan potongan dokumen sumber pada panel kanan lengkap dengan skor kemiripan "
    "semantik riil dan lokasi pasal masing-masing."
))
parts.append(g.image_paragraph("rId13", 5486400, 4191000, 102, "jawaban_sitasi_screenshot.png",
                                "Contoh interaksi chatbot dengan jawaban bersitasi dan panel sumber dokumen"))
parts.append(g.caption("Gambar 4.2 Contoh Interaksi Chatbot dengan Jawaban Bersitasi dan Panel Sumber Dokumen"))

with open("bab4_part1.xml", "w", encoding="utf-8") as f:
    f.write("".join(parts))

print("Bab 4 part 1 selesai. Panjang XML:", sum(len(p) for p in parts))
