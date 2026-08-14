# Draft Presentasi (PPT): Perda AI - Chatbot Perda Kota Pekanbaru

Berikut adalah draf terstruktur untuk slide PowerPoint (PPT) Anda. Anda dapat menyalin isi teks ini ke dalam template presentasi Anda (seperti Canva atau Microsoft PowerPoint).

---

## Slide 1: Title Slide (Judul Utama)
**Teks Utama:** Perda AI: Asisten Cerdas Pencarian Peraturan Daerah Kota Pekanbaru
**Sub-teks:** Memanfaatkan Teknologi *Retrieval-Augmented Generation* (RAG) dan LLM untuk Navigasi Hukum Daerah.
**Visual/Gambar:** Logo Universitas/Instansi Anda bersanding dengan ikon Timbangan Hukum atau ilustrasi Robot AI bernuansa hijau.
**Speaker Notes:** "Selamat pagi/siang semuanya. Hari ini saya akan mempresentasikan hasil proyek NLP saya, yaitu pengembangan Perda AI, sebuah asisten virtual cerdas berbasis RAG untuk membantu masyarakat dan aparat mencari informasi spesifik dari ratusan dokumen Perda Kota Pekanbaru."

---

## Slide 2: Latar Belakang Masalah
**Teks:**
- **Volume Dokumen Besar:** Terdapat ratusan dokumen hukum (168 Perda & Perwa) dengan ribuan halaman teks.
- **Pencarian Konvensional Lambat:** Mencari aturan spesifik (misal: "Sanksi buang sampah") menggunakan metode pencarian kata kunci biasa (Ctrl+F) sangat tidak efisien.
- **Kurangnya Konteks:** Masyarakat awam sering kesulitan memahami bahasa hukum karena tidak ada yang merangkumnya ke bahasa sehari-hari.
**Visual/Gambar:** Ikon tumpukan kertas dokumen yang berantakan, dan ilustrasi orang kebingungan mencari dokumen dengan kaca pembesar.

---

## Slide 3: Solusi yang Ditawarkan
**Teks:**
Membangun asisten percakapan cerdas yang dapat:
- ⚡ **Memahami Bahasa Alami (NLP):** Pengguna bisa bertanya layaknya berbicara dengan manusia biasa.
- 🎯 **Akurasi Tinggi:** Mengambil konteks langsung dari dokumen hukum asli sehingga jawaban tidak mengarang (*halusinasi*).
- ⏱️ **Cepat & Transparan:** Langsung merangkum jawaban sekaligus memberikan bukti pasal referensinya.
**Visual/Gambar:** Panah alur dari [Pengguna bertanya] ➔ [Sistem Perda AI] ➔ [Jawaban Rangkuman Cepat].

---

## Slide 4: Arsitektur Sistem (RAG Pipeline)
**Teks:**
Cara Kerja Sistem (Retrieval-Augmented Generation):
1. **Data Ingestion:** File PDF Perda/Perwa diekstrak dan dipecah (*chunking*).
2. **Embedding:** Teks diubah menjadi vektor (HuggingFace/Google).
3. **Vector Database:** Disimpan dalam **ChromaDB**.
4. **Retrieval:** Saat pengguna bertanya, sistem mencari dokumen paling relevan di ChromaDB.
5. **Generation:** Dokumen tersebut dikirim ke LLM (Google Gemini / NVIDIA) untuk dirangkum menjadi jawaban akhir.
**Visual/Gambar:** Diagram alir (Flowchart) arsitektur RAG. *(Anda bisa membuat blok kotak: PDF -> Text Splitter -> Embedding -> Vector DB -> Retrieval -> LLM -> User).*

---

## Slide 5: Teknologi yang Digunakan (Tech Stack)
**Teks:**
- **Antarmuka (Frontend):** Streamlit (Python)
- **Framework AI/NLP:** LangChain
- **Database Vektor:** ChromaDB
- **Model Embedding:** HuggingFace `sentence-transformers/all-MiniLM-L6-v2` (Lokal & Cepat)
- **Model LLM:** Meta Llama-3.1 (70B Instruct) via NVIDIA AI Endpoints
- **Database Riwayat:** SQLite (Menyimpan sesi percakapan secara lokal)
**Visual/Gambar:** Kumpulan logo teknologi (Streamlit, LangChain, ChromaDB, HuggingFace, Meta Llama, NVIDIA).

---

 