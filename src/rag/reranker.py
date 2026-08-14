"""
Cross-Encoder Reranker - Chatbot Perda Kota Pekanbaru
=====================================================
Tahap pemeringkatan ulang (Stage-3) setelah pencarian vektor: pasangan
(query, chunk) dinilai langsung oleh cross-encoder multibahasa sehingga
urutan konteks yang diserahkan ke LLM jauh lebih presisi dibandingkan
skor bi-encoder (cosine similarity) saja.

Model berjalan lokal di CPU (unduhan sekali dari HuggingFace).
"""

import logging
import math
from typing import List

from langchain_core.documents import Document

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import RERANKER_MODEL

logger = logging.getLogger(__name__)

_MODEL = None


def _get_model():
    """Lazy-load CrossEncoder (sekali per proses)."""
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import CrossEncoder
        logger.info(f"Memuat reranker cross-encoder: {RERANKER_MODEL}")
        _MODEL = CrossEncoder(RERANKER_MODEL, max_length=512)
    return _MODEL


def rerank_documents(query: str, documents: List[Document], top_n: int) -> List[Document]:
    """
    Urutkan ulang dokumen berdasarkan skor cross-encoder terhadap query,
    lalu kembalikan top_n teratas. Skor (sigmoid, 0-1) disimpan di
    metadata['rerank_score']; metadata['relevance_score'] (cosine) tetap ada.

    Jika reranker gagal dimuat (mis. tidak ada internet untuk unduhan pertama),
    kembalikan urutan asli sebagai fallback agar sistem tetap berfungsi.
    """
    if not documents:
        return []
    try:
        model = _get_model()
        pairs = [(query, doc.page_content) for doc in documents]
        scores = model.predict(pairs)
        for doc, raw in zip(documents, scores):
            doc.metadata["rerank_score"] = round(1.0 / (1.0 + math.exp(-float(raw))), 4)
        documents = sorted(documents, key=lambda d: d.metadata["rerank_score"], reverse=True)
        return documents[:top_n]
    except Exception as e:
        logger.error(f"Reranker gagal ({e}); memakai urutan cosine similarity asli.")
        return documents[:top_n]
