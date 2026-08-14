# 🏛️ Chatbot Layanan Informasi Peraturan Daerah Kota Pekanbaru

> **Pengembangan Chatbot Berbasis Web Menggunakan Pendekatan Retrieval-Augmented Generation (RAG) dan Evaluasi RAGAS**

## 📖 Deskripsi

Chatbot berbasis web yang membantu masyarakat mengakses informasi **Peraturan Daerah (Perda) Kota Pekanbaru**. Sistem menggunakan pendekatan **Graph-Augmented RAG** dengan arsitektur retrieval bertingkat:

1. **Stage 1 (Neo4j)** — Navigasi hierarki tematik (Tema → Topik → Subtopik → Perda)
2. **Stage 2 (ChromaDB)** — Pencarian semantik pada chunk dokumen yang telah difilter

## 🏗️ Arsitektur

```
User Query
    │
    ▼
Knowledge Graph (Stage 1: Tema → Topik → Subtopik → Perda)
   Neo4j bila server aktif; jika tidak, Local Graph in-memory (fallback otomatis)
    │
    ▼
ChromaDB Vector Search (Stage 2: Filtered semantic search)
    │
    ▼
LLM Generation (NVIDIA nemotron-super-49b atau Google Gemini)
    │
    ▼
Jawaban + Sumber Referensi Perda
```

## 🛠️ Tech Stack

| Komponen | Teknologi |
|----------|-----------|
| LLM | NVIDIA AI Endpoints (`nvidia/llama-3.3-nemotron-super-49b-v1`) — bisa diganti ke Google Gemini |
| Embedding | HuggingFace `paraphrase-multilingual-MiniLM-L12-v2` (lokal, multilingual, 384-dim) |
| Graph Database | Neo4j (opsional) — ada **Local Graph fallback** sehingga GraphRAG tetap jalan tanpa Neo4j |
| Vector Database | ChromaDB |
| Web Framework | Streamlit |
| Orchestration | LangChain |
| Evaluasi | RAGAS (opsional) |

## 🚀 Instalasi & Menjalankan

### Prerequisites
- Python 3.10+ (repo ini diuji pada Python 3.14)
- NVIDIA API Key ([build.nvidia.com](https://build.nvidia.com)) atau Google Gemini API Key
- (Opsional) Neo4j Community Edition untuk Knowledge Graph Stage 1

### Setup

```bash
# 1. Clone repository
git clone <repo-url>
cd Project_NLP

# 2. Buat virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# 3. Install dependencies (runtime aplikasi)
pip install -r requirements.txt
# (Opsional) untuk evaluasi RAGAS — butuh Microsoft C++ Build Tools di Python 3.14:
# pip install -r requirements-eval.txt

# 4. Setup environment variables
copy .env.example .env
# Edit .env: isi NVIDIA_API_KEY (LLM_PROVIDER sudah "nvidia" secara default),
# atau set LLM_PROVIDER=gemini dan isi GEMINI_API_KEY.
# Tanpa API key valid, aplikasi tetap jalan dalam "Mock Mode" untuk demo UI.

# 5. (Opsional) Bangun ulang index bila ganti model embedding
#    ChromaDB bawaan repo sudah terisi (multilingual). Bila mengganti HF_EMBEDDING_MODEL,
#    bangun ulang tanpa perlu data mentah:
python reindex_chromadb.py
#    Knowledge Graph: Neo4j opsional. Tanpa Neo4j, GraphRAG otomatis memakai Local Graph.
#    (Jika punya Neo4j) python build_graph.py

# 6. Jalankan aplikasi
streamlit run app/main.py

# 7. (Opsional) Evaluasi RAGAS + grafik ablation
python -m src.evaluation.ragas_eval   # -> eval_results_graph.json & eval_results_standard.json
python -m src.evaluation.metrics      # -> data/evaluation/ablation_study.png
```

> **GraphRAG tanpa Neo4j:** Stage-1 (Tema→Topik→Subtopik→Perda) memakai Neo4j bila server aktif;
> jika tidak, otomatis memakai **Local Graph** in-memory dari `data/metadata/` (fungsi & format `perda_id` sama).
>
> **Catatan provider:** `LLM_PROVIDER` di `.env` bisa diisi `nvidia` (default) atau `gemini`.
> `EMBEDDING_PROVIDER` **harus** `huggingface` bila memakai `chroma_db` bawaan; ganti model lewat
> `HF_EMBEDDING_MODEL` lalu jalankan `python reindex_chromadb.py`.

### Atau menggunakan script:
```bash
run_app.bat
```

## 📊 Evaluasi RAGAS

| Metrik | Deskripsi | Target |
|--------|-----------|--------|
| Faithfulness | Jawaban sesuai konteks | > 0.8 |
| Answer Relevancy | Jawaban relevan dengan pertanyaan | > 0.8 |
| Context Precision | Konteks yang di-retrieve relevan | > 0.7 |
| Context Recall | Semua info yang dibutuhkan ter-retrieve | > 0.7 |

## 📁 Struktur Proyek

```
Project_NLP/
├── data/                   # Data Perda & metadata
├── src/                    # Source code
│   ├── data_processing/    # Pipeline pengolahan data
│   ├── knowledge_graph/    # Neo4j Knowledge Graph
│   ├── rag/                # Core RAG pipeline
│   └── evaluation/         # Evaluasi RAGAS
├── app/                    # Streamlit web app
├── notebooks/              # Jupyter notebooks
├── tests/                  # Unit tests
├── config.py               # Konfigurasi global
├── ingest.py               # Script ingest data
└── build_graph.py          # Script bangun graph
```

## 📝 Lisensi

Proyek ini dikembangkan sebagai bagian dari skripsi/tugas akhir.

## 👤 Penulis

[Nama Anda] — [Universitas Anda]
