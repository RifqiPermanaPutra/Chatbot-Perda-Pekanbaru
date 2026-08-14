"""
Embedding Wrapper - Chatbot Perda Kota Pekanbaru
================================================
Modul untuk menginisialisasi fungsi embedding.
Menggunakan NVIDIA AI Endpoints (NVIDIAEmbeddings) sebagai model utama,
dengan fallback ke HuggingFace Embeddings lokal jika API key tidak tersedia.
"""

import logging
from langchain_core.embeddings import Embeddings

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import LLM_PROVIDER, EMBEDDING_PROVIDER, NVIDIA_API_KEY, EMBEDDING_MODEL, GEMINI_API_KEY, HF_EMBEDDING_MODEL

logger = logging.getLogger(__name__)

class MockEmbeddings(Embeddings):
    """Fungsi embedding dummy/mock untuk pengujian cepat tanpa koneksi internet."""
    def embed_documents(self, texts):
        # Kembalikan dimensi vector standard 768 (atau sesuai kebutuhan)
        return [[0.1] * 768 for _ in texts]

    def embed_query(self, text):
        return [0.1] * 768

import time

class RateLimitedGoogleEmbeddings(Embeddings):
    """
    Wrapper for GoogleGenerativeAIEmbeddings that adds rate limiting
    and retry mechanism to avoid 429 Resource Exhausted errors.
    """
    def __init__(self, google_api_key, model="models/gemini-embedding-001", batch_size=20, delay_seconds=2.0):
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        self.underlying = GoogleGenerativeAIEmbeddings(
            model=model,
            google_api_key=google_api_key
        )
        self.batch_size = batch_size
        self.delay_seconds = delay_seconds

    def embed_documents(self, texts):
        results = []
        total_texts = len(texts)
        logger.info(f"Memulai embedding {total_texts} dokumen menggunakan RateLimitedGoogleEmbeddings...")
        
        for i in range(0, total_texts, self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_num = i // self.batch_size + 1
            total_batches = (total_texts + self.batch_size - 1) // self.batch_size
            
            logger.info(f"  -> Memproses batch {batch_num}/{total_batches} (ukuran: {len(batch)} chunks)")
            
            # Retry mechanism
            retries = 5
            for attempt in range(retries):
                try:
                    batch_embeddings = self.underlying.embed_documents(batch)
                    results.extend(batch_embeddings)
                    break
                except Exception as e:
                    if "429" in str(e) or "quota" in str(e).lower() or "exhausted" in str(e).lower():
                        if attempt < retries - 1:
                            sleep_time = (attempt + 1) * 15  # Backoff: 15s, 30s, 45s, 60s
                            logger.warning(f"  ⚠️ Terkena limit API (429). Mencoba kembali dalam {sleep_time} detik... (Attempt {attempt+1}/{retries})")
                            time.sleep(sleep_time)
                        else:
                            logger.error(f"  ❌ Gagal setelah {retries} percobaan karena limit API.")
                            raise e
                    else:
                        logger.error(f"  ❌ Error tidak terduga saat embed: {e}")
                        raise e
            
            # Delay between batches
            if i + self.batch_size < total_texts:
                time.sleep(self.delay_seconds)
                
        logger.info(f"✅ Selesai meng-embed {total_texts} dokumen.")
        return results

    def embed_query(self, text):
        retries = 5
        for attempt in range(retries):
            try:
                return self.underlying.embed_query(text)
            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower() or "exhausted" in str(e).lower():
                    if attempt < retries - 1:
                        sleep_time = (attempt + 1) * 5
                        logger.warning(f"  ⚠️ embed_query terkena rate limit. Mencoba kembali dalam {sleep_time} detik...")
                        time.sleep(sleep_time)
                    else:
                        raise e
                else:
                    raise e

_embedding_instance = None

def get_embedding_function() -> Embeddings:
    """
    Mengembalikan instance Embedding yang dikonfigurasi (dengan caching singleton).
    
    Returns:
        Embeddings: Objek embedding dari LangChain
    """
    global _embedding_instance
    if _embedding_instance is not None:
        return _embedding_instance

    # ----------------------------------------------------
    # HuggingFace Local Embeddings
    # ----------------------------------------------------
    if EMBEDDING_PROVIDER.lower() == "huggingface":
        try:
            try:
                from langchain_huggingface import HuggingFaceEmbeddings
            except ImportError:
                from langchain_community.embeddings import HuggingFaceEmbeddings
            logger.info(f"Using HuggingFace lokal ({HF_EMBEDDING_MODEL}) untuk embeddings")
            _embedding_instance = HuggingFaceEmbeddings(
                model_name=HF_EMBEDDING_MODEL,
                model_kwargs={'device': 'cpu'}
            )
            return _embedding_instance
        except Exception as e:
            logger.error(f"Gagal menginisialisasi HuggingFace lokal: {e}")
            logger.info("Mencoba menggunakan fallback MockEmbeddings...")
            _embedding_instance = MockEmbeddings()
            return _embedding_instance

    # ----------------------------------------------------
    # Google Gemini Embeddings
    # ----------------------------------------------------
    elif EMBEDDING_PROVIDER.lower() == "gemini":
        is_valid_key = (
            GEMINI_API_KEY and 
            GEMINI_API_KEY != "your_gemini_api_key_here" and 
            not GEMINI_API_KEY.startswith("your_")
        )
        if is_valid_key:
            try:
                logger.info("Using Rate-Limited Google Gemini AI Embeddings (models/gemini-embedding-001)")
                _embedding_instance = RateLimitedGoogleEmbeddings(
                    google_api_key=GEMINI_API_KEY,
                    model="models/gemini-embedding-001"
                )
                return _embedding_instance
            except Exception as e:
                logger.error(f"Gagal menginisialisasi Google Gemini Embeddings: {e}")
                logger.info("Mencoba menggunakan fallback lokal...")
        else:
            logger.warning("GEMINI_API_KEY tidak diatur. Menggunakan MockEmbeddings.")
            
    # ----------------------------------------------------
    # NVIDIA Embeddings
    # ----------------------------------------------------
    elif EMBEDDING_PROVIDER.lower() == "nvidia":
        is_valid_key = (
            NVIDIA_API_KEY and 
            NVIDIA_API_KEY != "nvapi-your_api_key_here" and 
            not NVIDIA_API_KEY.startswith("your_")
        )
        if is_valid_key:
            try:
                from langchain_nvidia_ai_endpoints import NVIDIAEmbeddings
                logger.info(f"Using NVIDIA AI Endpoints for embeddings: {EMBEDDING_MODEL}")
                _embedding_instance = NVIDIAEmbeddings(
                    model=EMBEDDING_MODEL,
                    nvidia_api_key=NVIDIA_API_KEY,
                    model_type="query"
                )
                return _embedding_instance
            except Exception as e:
                logger.error(f"Gagal menginisialisasi NVIDIA Embeddings: {e}")
                logger.info("Mencoba menggunakan fallback lokal...")
            
    # Fallback default
    try:
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
        except ImportError:
            from langchain_community.embeddings import HuggingFaceEmbeddings
        logger.info(f"Using HuggingFace lokal ({HF_EMBEDDING_MODEL}) untuk embeddings")
        _embedding_instance = HuggingFaceEmbeddings(
            model_name=HF_EMBEDDING_MODEL,
            model_kwargs={'device': 'cpu'}
        )
        return _embedding_instance
    except Exception as e:
        logger.error(f"Gagal menginisialisasi HuggingFace lokal: {e}")
        logger.warning("Menggunakan MockEmbeddings (Hanya untuk pengujian offline/debug!).")
        _embedding_instance = MockEmbeddings()
        return _embedding_instance

