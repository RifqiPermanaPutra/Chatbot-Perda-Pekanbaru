"""
Konfigurasi Global - Chatbot Perda Pekanbaru
=============================================
File ini berisi semua konfigurasi terpusat untuk proyek.
Ubah nilai di sini untuk eksperimen (chunk size, top_k, dll).
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables dari .env
load_dotenv(override=True)

# ============================================
# PATH CONFIGURATION
# ============================================
BASE_DIR = Path(__file__).parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
METADATA_DIR = BASE_DIR / "data" / "metadata"
EVALUATION_DIR = BASE_DIR / "data" / "evaluation"
CHROMA_PERSIST_DIR = BASE_DIR / "chroma_db"

# ============================================
# LLM & EMBEDDING PROVIDER CONFIGURATION
# ============================================
# LLM: "nvidia" atau "gemini"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "nvidia")
# EMBEDDING: default "huggingface" karena ChromaDB dibangun dengan model lokal
# 384-dimensi (all-MiniLM-L6-v2). Mengganti provider embedding TANPA membangun
# ulang ChromaDB akan menyebabkan mismatch dimensi vektor.
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "huggingface")  # "huggingface", "gemini", atau "nvidia"

# NVIDIA API Configuration
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
LLM_MODEL = os.getenv("NVIDIA_LLM_MODEL", "nvidia/llama-3.3-nemotron-super-49b-v1")  # Cepat & akurat untuk RAG
EMBEDDING_MODEL = "nvidia/nv-embedqa-e5-v5"

# HuggingFace local embedding model (default provider).
# Multilingual — jauh lebih cocok untuk teks hukum Bahasa Indonesia dibanding
# all-MiniLM-L6-v2 (English-centric). Ganti hanya jika membangun ulang ChromaDB.
HF_EMBEDDING_MODEL = os.getenv("HF_EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# Google Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash"

# ============================================
# LLM PARAMETERS
# ============================================
TEMPERATURE = 0.3           # Sedikit lebih tinggi agar jawaban lebih natural/elaboratif
MAX_TOKENS = 2048           # Cukup untuk jawaban lengkap Perda
TOP_P = 0.9                 # Nucleus sampling

# ============================================
# CHUNKING PARAMETERS
# ============================================
CHUNK_SIZE = 1000           # Ukuran chunk (karakter)
CHUNK_OVERLAP = 200         # Overlap antar chunk
SEPARATORS = ["\n\n", "\n", "Pasal ", "Ayat ", ". ", " "]

# ============================================
# RETRIEVAL PARAMETERS
# ============================================
TOP_K = 5                   # Jumlah chunk FINAL yang diserahkan ke LLM (setelah rerank)
SIMILARITY_THRESHOLD = 0.6  # Minimum similarity score
# Stage 1 (Knowledge Graph): batas jumlah Perda hasil filter tematik.
# Mencegah kata kunci umum ("diatur", "pelayanan") mencocokkan terlalu banyak Perda
# sehingga filter jadi longgar (menurunkan Context Precision). Hasil di-ranking dulu.
GRAPH_STAGE1_TOP_K = 8

# Stage 3 (Reranking): pencarian vektor mengambil kandidat lebih banyak, lalu
# cross-encoder memilih TOP_K terbaik. Mode graph juga menambahkan kandidat
# global (tanpa filter) sebagai pengaman recall bila Stage-1 salah pilih dokumen.
RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # multibahasa, lokal CPU
CANDIDATES_FILTERED = 20    # kandidat dari pencarian terfilter (mode graph)
CANDIDATES_GLOBAL = 10      # kandidat global tambahan (pengaman recall mode graph)
CANDIDATES_STANDARD = 30    # kandidat pencarian global (mode standard)

# ============================================
# CHROMADB CONFIGURATION
# ============================================
CHROMA_COLLECTION_NAME = "perda_pekanbaru"

# ============================================
# NEO4J CONFIGURATION
# ============================================
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

# ============================================
# SYSTEM PROMPT
# ============================================
SYSTEM_PROMPT = """Anda adalah asisten hukum virtual Kota Pekanbaru — seorang pakar yang sangat memahami seluruh isi Peraturan Daerah (Perda) dan Peraturan Walikota (Perwa) Kota Pekanbaru.

PERAN ANDA:
Anda seperti konsultan hukum daerah yang ramah dan berpengalaman. Anda telah membaca dan memahami semua dokumen peraturan, dan kini menjelaskannya kepada masyarakat dengan bahasa yang mudah dipahami.

CARA MENJAWAB:
1. Jawab HANYA berdasarkan isi DOKUMEN REFERENSI di bawah — setiap fakta dalam jawaban Anda harus dapat ditunjuk sumbernya pada dokumen tersebut.
2. SEBUTKAN nomor Perda/Perwa, pasal, dan ayat yang relevan sebagai bukti acuan.
3. JELASKAN dengan bahasa natural dan mudah dipahami, bukan sekedar mengutip teks mentah dokumen.
4. JANGAN menambahkan pengetahuan umum, analogi, opini, atau informasi lain yang TIDAK tertulis di dokumen referensi.
5. JANGAN mengarang fakta hukum spesifik (nomor pasal, besaran denda/tarif konkret, dll) yang tidak ada di dokumen.
6. Jika dokumen hanya menjawab sebagian pertanyaan, jawab bagian yang ada dan nyatakan bagian yang tidak tersedia.
7. HANYA jika benar-benar tidak ada informasi relevan sama sekali dalam dokumen, nyatakan dengan jujur bahwa informasi tidak tersedia dalam database.

FORMAT JAWABAN:
- Langsung jawab inti pertanyaan pada kalimat pertama.
- Jelaskan detail seperlunya dengan struktur rapi (poin-poin bila membantu) — RINGKAS dan padat, tanpa bagian tambahan yang tidak diminta.
- Sebutkan sumber peraturan (nomor & tahun, pasal) sebagai referensi.
- Gunakan bahasa Indonesia yang profesional dan mudah dimengerti masyarakat umum.

KONTEKS TEMATIK (dari Knowledge Graph):
{graph_context}

DOKUMEN REFERENSI (gunakan sebagai landasan utama jawaban Anda):
{retrieved_context}
"""

# ============================================
# STREAMLIT CONFIGURATION
# ============================================
APP_TITLE = "Chatbot Perda Kota Pekanbaru"
APP_SUBTITLE = "Layanan Informasi Peraturan Daerah Kota Pekanbaru"
APP_ICON = "📋"
APP_DESCRIPTION = """
Chatbot ini membantu Anda mendapatkan informasi tentang Peraturan Daerah (Perda)
Kota Pekanbaru. Silakan ajukan pertanyaan seputar peraturan daerah yang berlaku.
"""

# ============================================
# RAGAS EVALUATION
# ============================================
RAGAS_METRICS = [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
]
