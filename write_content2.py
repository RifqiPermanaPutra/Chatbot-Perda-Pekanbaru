# -*- coding: utf-8 -*-
"""Bagian 2: 4.2-4.5 dan BAB V."""
import build_bab45 as g
g._bm_counter[0] = 500  # rentang ID terpisah dari part 1 (mulai 200) agar tak bentrok

parts = []

# ---------------- 4.2 Hasil Evaluasi RAGAS ----------------
parts.append(g.heading2("4.2 Hasil Evaluasi RAGAS"))

parts.append(g.heading3("4.2.1 Metodologi Evaluasi"))
parts.append(g.para(
    "Evaluasi kuantitatif dilakukan menggunakan framework RAGAS (Retrieval-Augmented "
    "Generation Assessment) versi 0.4.3, dengan skema LLM-as-a-judge menggunakan model "
    "yang sama dengan model generatif sistem (NVIDIA llama-3.3-nemotron-super-49b-v1) "
    "sebagai penilai otomatis. Empat metrik yang diukur adalah Faithfulness, Answer "
    "Relevancy, Context Precision, dan Context Recall, sebagaimana telah dijelaskan pada "
    "sub-bab 2.6. Evaluasi dilakukan dalam bentuk ablation study (studi ablasi) dengan "
    "membandingkan dua konfigurasi sistem pada dataset pertanyaan yang identik:"
))
parts.append(g.bullet([("Graph-Augmented RAG", "bolditalic"), (" — retrieval dua tahap penuh (Stage 1 filtering tematik + Stage 2 pencarian semantik).", "normal")]))
parts.append(g.bullet([("Standard RAG", "bolditalic"), (" — retrieval satu tahap (hanya pencarian semantik pada ChromaDB tanpa penyaringan tematik Stage 1), untuk mengisolasi pengaruh komponen Knowledge Graph terhadap kualitas jawaban.", "normal")]))
parts.append(g.para(
    "Dataset evaluasi (golden dataset) disusun sebanyak 25 pasang pertanyaan dan jawaban "
    "acuan (ground truth) yang mencakup berbagai tema Perda/Perwa. Mengingat setiap "
    "evaluasi RAGAS memerlukan beberapa kali pemanggilan LLM-as-a-judge per pertanyaan "
    "(satu kali per metrik), dan mengingat keterbatasan kapasitas (rate limit) pada tingkat "
    "akses gratis (free-tier) NVIDIA API yang digunakan pada penelitian ini, evaluasi hasil "
    "kuantitatif yang dilaporkan pada sub-bab 4.2.2 dilakukan pada sub-sampel representatif "
    "sebanyak 8 pertanyaan dari total 25 pertanyaan dataset, yang dipilih agar mencakup "
    "keragaman tema (persampahan, kesehatan, transportasi, tata ruang, dan lain-lain). "
    "Skrip evaluasi (src/evaluation/ragas_eval.py) mendukung eksekusi penuh terhadap "
    "seluruh 25 pertanyaan dan disarankan dijalankan ulang dengan jangka waktu yang lebih "
    "leluasa (atau menggunakan akses API berbayar) untuk memperoleh hasil dengan presisi "
    "statistik yang lebih tinggi sebelum sidang akhir."
))

parts.append(g.heading3("4.2.2 Hasil Kuantitatif Ablation Study"))
parts.append(g.para(
    "Tabel 4.3 menyajikan hasil rerata skor RAGAS untuk kedua konfigurasi sistem pada "
    "delapan pertanyaan sampel. Nilai setiap metrik berada pada rentang 0 sampai 1, "
    "dengan nilai yang lebih tinggi menunjukkan performa yang lebih baik."
))
parts.append(g.table(
    headers=["Metrik", "Graph-Augmented RAG", "Standard RAG", "Selisih"],
    rows=[
        ["Faithfulness", "F_GRAPH_TOKEN", "F_STD_TOKEN", "F_DELTA_TOKEN"],
        ["Answer Relevancy", "AR_GRAPH_TOKEN", "AR_STD_TOKEN", "AR_DELTA_TOKEN"],
        ["Context Precision", "CP_GRAPH_TOKEN", "CP_STD_TOKEN", "CP_DELTA_TOKEN"],
        ["Context Recall", "CR_GRAPH_TOKEN", "CR_STD_TOKEN", "CR_DELTA_TOKEN"],
    ],
    col_widths=[2600, 2100, 2100, 1704],
))
parts.append(g.caption("Tabel 4.3 Hasil Evaluasi RAGAS: Graph-Augmented RAG vs Standard RAG (N=8)"))
parts.append(g.image_paragraph("rId14", 4800600, 2880360, 103, "ablation_chart.png",
                                "Grafik perbandingan skor RAGAS Graph-RAG vs Standard RAG"))
parts.append(g.caption("Gambar 4.3 Grafik Perbandingan Skor RAGAS: Graph-Augmented RAG vs Standard RAG"))

parts.append(g.heading3("4.2.3 Analisis dan Interpretasi Hasil"))
parts.append(g.para("__RAGAS_ANALYSIS__"))
parts.append(g.para(
    "Perlu dicatat bahwa ukuran sampel (N=8) yang digunakan pada evaluasi ini relatif "
    "kecil untuk penarikan kesimpulan statistik yang kuat, sehingga hasil pada sub-bab ini "
    "sebaiknya dimaknai sebagai indikasi awal (preliminary evidence) yang konsisten dengan "
    "hipotesis penelitian, bukan sebagai bukti konklusif. Evaluasi lanjutan dengan dataset "
    "penuh (N=25) atau lebih besar disarankan untuk memperkuat validitas temuan ini "
    "sebelum publikasi akhir."
))

# ---------------- 4.3 Pembahasan terhadap Rumusan Masalah ----------------
parts.append(g.heading2("4.3 Pembahasan terhadap Rumusan Masalah"))
parts.append(g.para(
    "Sub-bab ini mengaitkan hasil implementasi dan pengujian pada sub-bab 4.1 dan 4.2 "
    "dengan tiga rumusan masalah penelitian yang ditetapkan pada Bab I."
))
parts.append(g.para([
    ("Rumusan Masalah 1 ", "bold"),
    ("— Perancangan dan pembangunan sistem chatbot dengan arsitektur RAG yang "
     "mengintegrasikan pencarian deterministik pada Knowledge Graph dan pencarian "
     "semantik pada Vector Database telah berhasil diimplementasikan dan berfungsi "
     "sebagaimana dirancang, terbukti dari hasil pengujian fungsional pada Tabel 4.2 yang "
     "menunjukkan bahwa mekanisme two-stage retrieval secara konsisten menemukan dokumen "
     "yang relevan. Sistem berjalan sebagai aplikasi web menggunakan Streamlit dengan "
     "antarmuka yang responsif, sebagaimana ditunjukkan pada Gambar 4.1 dan 4.2.", "normal"),
]))
parts.append(g.para([
    ("Rumusan Masalah 2 ", "bold"),
    ("— Struktur hierarki dokumen Perda telah berhasil dimodelkan ke dalam ontologi "
     "tematik tiga tingkat (Tema → Topik → Subtopik) yang mencakup 11 Tema utama dan "
     "seluruh 168 dokumen (Tabel 4.1), serta diimplementasikan ke dalam struktur graf "
     "(node dan relasi) yang dapat dibaca secara komputasional, baik melalui Neo4j maupun "
     "melalui mekanisme cadangan Local Graph yang isomorfik sebagaimana dijelaskan pada "
     "sub-bab 4.1.3.", "normal"),
]))
parts.append(g.para([
    ("Rumusan Masalah 3 ", "bold"),
    ("— Tingkat performa dan keandalan jawaban chatbot telah diukur menggunakan framework "
     "RAGAS pada empat metrik (Faithfulness, Answer Relevancy, Context Precision, dan "
     "Context Recall), dengan hasil ablation study yang dipaparkan pada Tabel 4.3. Hasil "
     "ini memberikan bukti kuantitatif awal mengenai kontribusi komponen Knowledge Graph "
     "terhadap kualitas retrieval dan jawaban sistem.", "normal"),
]))

# ---------------- 4.4 Keterbatasan Penelitian ----------------
parts.append(g.heading2("4.4 Keterbatasan Penelitian"))
parts.append(g.para(
    "Beberapa keterbatasan diidentifikasi selama pelaksanaan penelitian ini dan perlu "
    "diperhatikan dalam menginterpretasikan hasil yang telah dipaparkan:"
))
parts.append(g.bullet([
    ("Kualitas OCR dokumen lama. ", "bold"),
    ("Sebagian dokumen Perda/Perwa terbitan sebelum tahun 2022 merupakan hasil pemindaian "
     "kualitas rendah sehingga mengandung kesalahan pengenalan karakter yang berpotensi "
     "memengaruhi kualitas retrieval pada dokumen-dokumen tersebut.", "normal"),
]))
parts.append(g.bullet([
    ("Layanan Neo4j tidak dijalankan sebagai server aktif. ", "bold"),
    ("Pengujian Stage 1 dilakukan melalui mekanisme cadangan Local Graph yang secara "
     "logis identik, namun performa Neo4j sebagai basis data graf sesungguhnya (termasuk "
     "kemampuan traversal relasi yang lebih kompleks) belum diuji secara langsung pada "
     "lingkungan produksi.", "normal"),
]))
parts.append(g.bullet([
    ("Keterbatasan throughput API LLM gratis. ", "bold"),
    ("Evaluasi RAGAS kuantitatif pada sub-bab 4.2 dilakukan pada sub-sampel N=8 dari total "
     "25 pertanyaan dataset evaluasi karena keterbatasan rate limit pada tingkat akses "
     "gratis penyedia API, sehingga hasil yang diperoleh bersifat indikatif dan perlu "
     "diperkuat dengan pengujian pada dataset yang lebih besar.", "normal"),
]))
parts.append(g.bullet([
    ("Ukuran dataset evaluasi. ", "bold"),
    ("Dataset evaluasi berjumlah 25 pertanyaan relatif kecil dibandingkan dengan cakupan "
     "168 dokumen dalam korpus, sehingga belum merepresentasikan seluruh variasi topik "
     "dan jenis pertanyaan yang mungkin diajukan pengguna pada penggunaan nyata.", "normal"),
]))

with open("bab4_part2.xml", "w", encoding="utf-8") as f:
    f.write("".join(parts))
print("Bab 4 part 2 selesai. Panjang:", sum(len(p) for p in parts))
