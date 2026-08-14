# -*- coding: utf-8 -*-
"""Bagian 3: BAB V — KESIMPULAN DAN SARAN."""
import build_bab45 as g
g._bm_counter[0] = 700  # rentang ID terpisah dari part 1 & 2

parts = []

parts.append(g.heading1("BAB V", "KESIMPULAN DAN SARAN"))

parts.append(g.heading2("5.1 Kesimpulan"))
parts.append(g.para(
    "Berdasarkan hasil perancangan, implementasi, dan pengujian yang telah dipaparkan "
    "pada Bab IV, dapat ditarik kesimpulan sebagai berikut:"
))
parts.append(g.para([
    ("1. ", "bold"),
    ("Sistem chatbot layanan informasi Peraturan Daerah Kota Pekanbaru berbasis web telah "
     "berhasil dirancang dan dibangun menggunakan arsitektur Retrieval-Augmented "
     "Generation (RAG) yang mengintegrasikan pencarian deterministik pada Knowledge Graph "
     "(Neo4j, dengan mekanisme cadangan Local Graph) pada tahap Stage 1, dan pencarian "
     "semantik pada Vector Database (ChromaDB) pada tahap Stage 2. Sistem mampu memproses "
     "168 dokumen Peraturan Daerah dan Peraturan Walikota Kota Pekanbaru yang terbagi "
     "menjadi 6.728 potongan teks (chunk), serta menghasilkan jawaban yang menyertakan "
     "rujukan pasal dan ayat secara presisi melalui antarmuka web yang interaktif.", "normal"),
]))
parts.append(g.para([
    ("2. ", "bold"),
    ("Struktur hierarki dokumen Peraturan Daerah telah berhasil dimodelkan ke dalam "
     "ontologi tematik tiga tingkat (Tema → Topik → Subtopik → Dokumen) yang mencakup 11 "
     "Tema utama, dan diimplementasikan ke dalam struktur graf yang dapat dibaca secara "
     "komputasional, sehingga memungkinkan penyaringan hierarki hukum secara deterministik "
     "sebelum pencarian semantik dilakukan.", "normal"),
]))
parts.append(g.para([
    ("3. ", "bold"),
    ("Hasil evaluasi menggunakan framework RAGAS pada empat metrik (Faithfulness, Answer "
     "Relevancy, Context Precision, dan Context Recall) memberikan bukti kuantitatif awal "
     "mengenai performa dan keandalan sistem, serta mengindikasikan kontribusi komponen "
     "Knowledge Graph terhadap kualitas retrieval dibandingkan dengan pendekatan RAG "
     "standar tanpa penyaringan tematik, sebagaimana dipaparkan pada hasil ablation study "
     "(Tabel 4.3).", "normal"),
]))

parts.append(g.heading2("5.2 Saran"))
parts.append(g.para(
    "Berdasarkan keterbatasan penelitian yang telah diuraikan pada sub-bab 4.4, berikut "
    "adalah saran untuk pengembangan dan penelitian lanjutan:"
))
parts.append(g.bullet([
    ("Penerapan Neo4j sebagai layanan produksi. ", "bold"),
    ("Menjalankan Neo4j sebagai server basis data graf yang aktif secara permanen (baik "
     "melalui Neo4j Desktop, Docker, maupun layanan cloud seperti Neo4j Aura) untuk "
     "memanfaatkan kemampuan traversal relasi graf secara penuh pada lingkungan produksi.", "normal"),
]))
parts.append(g.bullet([
    ("Perluasan dataset evaluasi. ", "bold"),
    ("Menambah jumlah pertanyaan pada dataset evaluasi RAGAS menjadi minimal 50-100 "
     "pertanyaan yang mencakup variasi tema dan tingkat kompleksitas yang lebih luas, "
     "serta menjalankan evaluasi pada keseluruhan dataset (bukan sub-sampel) untuk "
     "memperoleh hasil dengan signifikansi statistik yang lebih kuat.", "normal"),
]))
parts.append(g.bullet([
    ("Peningkatan kualitas data melalui OCR lanjutan. ", "bold"),
    ("Menerapkan teknik OCR yang lebih baik atau proses pembersihan teks (text cleaning) "
     "tambahan khusus untuk dokumen-dokumen lama hasil pemindaian kualitas rendah guna "
     "meningkatkan akurasi retrieval pada dokumen tersebut.", "normal"),
]))
parts.append(g.bullet([
    ("Penggunaan akses API dengan kapasitas lebih besar. ", "bold"),
    ("Mempertimbangkan penggunaan tingkat akses API berbayar atau model bahasa yang "
     "dihosting mandiri (self-hosted) untuk menghilangkan kendala rate limit yang membatasi "
     "kecepatan proses evaluasi otomatis pada penelitian ini.", "normal"),
]))
parts.append(g.bullet([
    ("Penambahan mekanisme reranking. ", "bold"),
    ("Mengintegrasikan model reranking (cross-encoder) setelah tahap Stage 2 untuk lebih "
     "meningkatkan metrik Context Precision, khususnya pada kueri dengan cakupan tematik "
     "yang luas.", "normal"),
]))
parts.append(g.bullet([
    ("Pengujian penerimaan pengguna (user acceptance testing). ", "bold"),
    ("Melibatkan masyarakat Kota Pekanbaru secara langsung sebagai responden untuk menguji "
     "kegunaan (usability) dan tingkat kepuasan pengguna terhadap sistem sebelum "
     "diterapkan secara luas sebagai layanan publik.", "normal"),
]))
parts.append(g.bullet([
    ("Penguatan keamanan dan pencatatan (logging) sistem. ", "bold"),
    ("Menambahkan mekanisme autentikasi, pembatasan laju permintaan (rate limiting), dan "
     "pencatatan aktivitas yang lebih komprehensif sebagai persiapan penerapan pada "
     "lingkungan produksi yang diakses oleh publik secara luas.", "normal"),
]))

with open("bab5.xml", "w", encoding="utf-8") as f:
    f.write("".join(parts))
print("Bab 5 selesai. Panjang:", sum(len(p) for p in parts))
