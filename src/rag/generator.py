"""
LLM Generator Wrapper - Chatbot Perda Kota Pekanbaru
===================================================
Modul untuk menginisialisasi model bahasa besar (LLM).
Provider yang didukung: NVIDIA AI Endpoints (ChatNVIDIA) dan Google Gemini.
Bila API key tidak tersedia, digunakan MockChatModel agar aplikasi tetap dapat
dijalankan (offline demo).
"""

import logging
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage, AIMessageChunk
from langchain_core.outputs import ChatResult, ChatGeneration, ChatGenerationChunk

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import (
    LLM_PROVIDER,
    NVIDIA_API_KEY,
    LLM_MODEL,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    TEMPERATURE,
    MAX_TOKENS,
    TOP_P
)


def _is_valid_key(value: str, *placeholders: str) -> bool:
    """Cek apakah sebuah API key sudah diisi dengan nilai yang valid (bukan placeholder)."""
    if not value or not value.strip():
        return False
    if value in placeholders:
        return False
    if value.startswith("your_"):
        return False
    return True

logger = logging.getLogger(__name__)

class MockChatModel(BaseChatModel):
    """Chat model dummy untuk pengujian lokal/offline tanpa API Key."""
    provider_name: str
    env_var_name: str
    
    @property
    def _llm_type(self) -> str:
        return f"mock-{self.provider_name.lower()}-chat"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        user_message = messages[-1].content
        system_content = messages[0].content if messages else ""
        
        response_text = (
            f"⚠️ **[MOCK MODE - {self.provider_name.upper()} API KEY BELUM DIKONFIGURASI]**\n\n"
            "Sistem RAG mendeteksi pertanyaan Anda:\n"
            f"> \"*{user_message}*\"\n\n"
            "**Konteks Dokumen yang di-retrieve:**\n"
            "Ini adalah contoh simulasi jawaban di Mock Mode. Dokumen pendukung akan ditampilkan di bawah.\n"
        )
        
        if "DOKUMEN REFERENSI" in system_content:
            doc_part = system_content.split("DOKUMEN REFERENSI", 1)[-1]
            # Buang sisa header hingga newline pertama agar hanya isi dokumen yang tampil
            if "\n" in doc_part:
                doc_part = doc_part.split("\n", 1)[-1]
            doc_part = doc_part.strip()
            response_text += doc_part[:1200] + "\n... [teks terpotong di Mock Mode] ..."
        else:
            response_text += "Tidak ada dokumen referensi."
            
        response_text += (
            f"\n\n*Silakan masukkan {self.env_var_name} yang valid di file `.env` "
            f"untuk mendapatkan jawaban riil dari model {self.provider_name}.*"
        )
        
        message = AIMessage(content=response_text)
        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        # Dapatkan respon lengkap dari _generate
        chat_result = self._generate(messages, stop, run_manager, **kwargs)
        content = chat_result.generations[0].message.content
        
        # Stream per kata untuk efek animasi halus
        import time
        words = content.split(" ")
        for i, word in enumerate(words):
            chunk_content = (" " if i > 0 else "") + word
            yield ChatGenerationChunk(message=AIMessageChunk(content=chunk_content))
            time.sleep(0.01)

_llm_instance = None

def get_llm() -> BaseChatModel:
    """
    Mengembalikan instance LLM yang terkonfigurasi sesuai provider pilihan (dengan caching singleton).
    
    Returns:
        BaseChatModel: Objek LLM ChatModel dari LangChain
    """
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    provider = LLM_PROVIDER.lower()

    # ----------------------------------------------------
    # Google Gemini Provider
    # ----------------------------------------------------
    if provider == "gemini":
        is_valid_key = _is_valid_key(GEMINI_API_KEY, "your_gemini_api_key_here")

        if is_valid_key:
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                logger.info(f"Using Google Gemini AI LLM: {GEMINI_MODEL}")
                _llm_instance = ChatGoogleGenerativeAI(
                    model=GEMINI_MODEL,
                    google_api_key=GEMINI_API_KEY,
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS,
                    top_p=TOP_P
                )
                return _llm_instance
            except Exception as e:
                logger.error(f"Gagal menginisialisasi ChatGoogleGenerativeAI: {e}")
                logger.info("Menggunakan MockChatModel...")
        else:
            logger.warning("GEMINI_API_KEY tidak diatur dengan benar di .env. Menggunakan MockChatModel.")
            
        _llm_instance = MockChatModel(provider_name="Google Gemini", env_var_name="GEMINI_API_KEY")
        return _llm_instance

    # ----------------------------------------------------
    # NVIDIA Nemotron/Llama Provider (default fallback)
    # ----------------------------------------------------
    else:
        is_valid_key = _is_valid_key(NVIDIA_API_KEY, "nvapi-your_api_key_here")

        if is_valid_key:
            try:
                from langchain_nvidia_ai_endpoints import ChatNVIDIA
                logger.info(f"Using NVIDIA AI Endpoints LLM: {LLM_MODEL}")
                _llm_instance = ChatNVIDIA(
                    model=LLM_MODEL,
                    nvidia_api_key=NVIDIA_API_KEY,
                    temperature=TEMPERATURE,
                    max_tokens=MAX_TOKENS,
                    top_p=TOP_P,
                    # Naikkan dari default 60s: model 49B kadang lambat menjawab
                    # pertanyaan panjang sehingga sebelumnya "Read timed out".
                    timeout=120,
                )
                return _llm_instance
            except Exception as e:
                logger.error(f"Gagal menginisialisasi ChatNVIDIA: {e}")
                logger.info("Menggunakan MockChatModel...")
        else:
            logger.warning("NVIDIA_API_KEY tidak diatur dengan benar di .env. Menggunakan MockChatModel.")
            
        _llm_instance = MockChatModel(provider_name="NVIDIA Nemotron", env_var_name="NVIDIA_API_KEY")
        return _llm_instance

