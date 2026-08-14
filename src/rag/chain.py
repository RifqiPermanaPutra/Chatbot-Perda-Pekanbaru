"""
RAG Chain Orchestrator - Chatbot Perda Kota Pekanbaru
=====================================================
Modul untuk mengorkestrasi alur RAG secara penuh:
Query -> Retrieval (Neo4j & ChromaDB) -> Prompt Formulation -> LLM Generation.
"""

import logging
from typing import Dict, Any, List
from langchain_core.messages import SystemMessage, HumanMessage

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.rag.embeddings import get_embedding_function
from src.rag.retriever import retrieve_context
from src.rag.generator import get_llm
from config import SYSTEM_PROMPT, TOP_K

logger = logging.getLogger(__name__)

import time

# Penanda error yang layak dicoba ulang (rate limit / kuota / server overload)
# lintas provider: Gemini (429/resource_exhausted/quota) dan NVIDIA
# (429/too many requests/overloaded).
_RETRYABLE_MARKERS = (
    "429", "529", "resource_exhausted", "quota",
    "overloaded", "rate_limit", "rate limit", "too many requests",
    # gangguan jaringan/timeout sementara — juga layak dicoba ulang (dulu tidak,
    # sehingga "Read timed out" langsung jadi jawaban error & dinilai 0 oleh RAGAS)
    "timed out", "timeout", "read timed out", "connection", "connectionerror",
    "temporarily unavailable", "503", "502", "504",
)


def _is_retryable_error(err_str: str) -> bool:
    return any(marker in err_str for marker in _RETRYABLE_MARKERS)

def invoke_with_retry(llm, messages, max_retries=6, initial_delay=4.0):
    """
    Memanggil LLM dengan mekanisme coba ulang otomatis (retry) jika terjadi
    error batas kecepatan (Rate Limit / 429) atau gangguan jaringan sementara.
    """
    delay = initial_delay
    for i in range(max_retries):
        try:
            return llm.invoke(messages)
        except Exception as e:
            err_str = str(e).lower()
            # Cek apakah error 429/529 (Rate Limit / Overloaded) untuk semua provider
            if _is_retryable_error(err_str):
                if i < max_retries - 1:
                    logger.warning(
                        f"⚠️ Batas kecepatan/kuota API terlampaui. "
                        f"Menunggu {delay} detik sebelum mencoba kembali (Percobaan {i+1}/{max_retries})..."
                    )
                    time.sleep(delay)
                    delay *= 2.0  # Exponential backoff
                    continue
            # Jika error jenis lain atau sudah mencapai batas percobaan
            raise e


def rewrite_query(original_query: str, llm, chat_history: List[Dict[str, str]] = None) -> str:
    """
    Menulis ulang pertanyaan kasual/tidak baku menjadi query hukum formal.
    DIOPTIMALKAN: Jika ada chat_history, lakukan query condensation (perangkuman).
    Jika tidak ada chat_history, skip rewriting jika query sudah cukup formal.
    """
    # Deteksi mock model agar tidak memanggil API
    if hasattr(llm, "provider_name") or (hasattr(llm, "_llm_type") and "mock" in llm._llm_type):
        return original_query

    # Format chat history jika tersedia
    formatted_history = ""
    if chat_history:
        # Ambil maksimal 6 pesan terakhir untuk efisiensi
        recent_history = chat_history[-6:]
        history_parts = []
        for msg in recent_history:
            role = "User" if msg["role"] == "user" else "Asisten"
            content = msg["content"]
            # Skip error atau pesan sistem
            if not content.startswith("❌") and not content.startswith("⚠️"):
                history_parts.append(f"{role}: {content}")
        if history_parts:
            formatted_history = "\n".join(history_parts)

    if formatted_history:
        # Query condensation prompt
        prompt = (
            "Anda adalah AI asisten hukum Kota Pekanbaru. Tugas Anda adalah membaca riwayat percakapan dan pertanyaan terbaru dari User, "
            "lalu menyusun ulang pertanyaan terbaru menjadi satu kalimat pertanyaan mandiri (standalone query) yang utuh, spesifik, "
            "dan formal dalam bahasa Indonesia.\n"
            "Gunakan konteks dari riwayat percakapan untuk memperjelas kata ganti atau singkatan (seperti 'ia', 'sanksinya', 'itu', 'perda ini').\n"
            "Kembalikan HANYA kalimat kueri mandiri tersebut, tanpa penjelasan dan tanda kutip tambahan.\n\n"
            f"Riwayat Percakapan:\n{formatted_history}\n\n"
            f"Pertanyaan Terbaru: \"{original_query}\"\n"
            "Pertanyaan Mandiri: "
        )
        try:
            response = invoke_with_retry(llm, [HumanMessage(content=prompt)])
            condensed = response.content.strip().strip('"').strip("'")
            logger.info(f"Query Condenser: '{original_query}' (with history) -> '{condensed}'")
            return condensed
        except Exception as e:
            logger.warning(f"Query Condenser gagal, menggunakan query asli: {e}")
            return original_query

    # Skip rewriting jika query tanpa history sudah jelas/formal
    HUKUM_KEYWORDS = ["perda", "perwa", "pasal", "ayat", "sanksi", "ketentuan", "tata cara",
                      "pengelolaan", "penyelenggaraan", "perlindungan", "pelaksanaan", "retribusi",
                      "anggaran", "keuangan", "kawasan", "pemberantasan", "pencegahan"]
    query_lower = original_query.lower()
    words = original_query.split()

    # Skip jika: sudah ada keyword hukum ATAU query sudah cukup panjang (sudah spesifik)
    is_already_formal = (
        any(kw in query_lower for kw in HUKUM_KEYWORDS) or
        len(words) >= 6
    )
    if is_already_formal:
        logger.info(f"Query Rewriter: Skip (sudah formal) -> '{original_query}'")
        return original_query

    prompt = (
        "Anda adalah query rewriter untuk sistem hukum Indonesia.\n"
        "Ubah pertanyaan kasual berikut menjadi query hukum formal dalam 1 kalimat singkat.\n"
        "Kembalikan HANYA kalimat query, tanpa penjelasan.\n\n"
        f"Pertanyaan: \"{original_query}\"\n"
        "Query Formal: "
    )
    
    try:
        response = invoke_with_retry(llm, [HumanMessage(content=prompt)])
        rewritten = response.content.strip().strip('"').strip("'")
        logger.info(f"Query Rewriter: '{original_query}' -> '{rewritten}'")
        return rewritten
    except Exception as e:
        logger.warning(f"Query Rewriter gagal, menggunakan query asli: {e}")
        return original_query


def prepare_rag_input(query: str, use_graph: bool = True, chat_history: List[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    Mempersiapkan input untuk RAG: query rewriting (dengan memori percakapan jika ada), retrieval, dan susun prompt.
    Mengembalikan data retrieval, list messages untuk LLM, dan model LLM.
    """
    logger.info(f"Mempersiapkan RAG input untuk query: '{query}' (Use Graph: {use_graph})")
    
    # 1. Dapatkan model LLM
    llm = get_llm()
    
    # 2. Tulis ulang query untuk mencari ke database secara optimal (Query Expansion + Condensation)
    search_query = rewrite_query(query, llm, chat_history)
    
    # 3. Dapatkan model embedding
    embeddings = get_embedding_function()
    
    # 4. Ambil konteks (Two-Stage Retrieval) menggunakan search_query
    graph_context, retrieved_context, documents = retrieve_context(
        query=search_query,
        embeddings=embeddings,
        top_k=TOP_K,
        use_graph=use_graph
    )
    
    # 5. Susun pesan prompt
    formatted_system_prompt = SYSTEM_PROMPT.format(
        graph_context=graph_context,
        retrieved_context=retrieved_context
    )
    
    messages = [
        SystemMessage(content=formatted_system_prompt),
        HumanMessage(content=query)
    ]
    
    return {
        "query": query,
        "search_query": search_query,
        "messages": messages,
        "graph_context": graph_context,
        "retrieved_context": retrieved_context,
        "source_documents": documents,
        "use_graph": use_graph,
        "llm": llm
    }


def run_rag_chain(query: str, use_graph: bool = True) -> Dict[str, Any]:
    """
    Menjalankan RAG chain lengkap secara sinkron (non-streaming).
    
    Args:
        query: Pertanyaan dari user
        use_graph: Apakah menggunakan Neo4j untuk Stage 1 Retrieval
        
    Returns:
        Dict berisi jawaban, dokumen sumber, dan konteks yang digunakan
    """
    # 1. Persiapkan input
    rag_input = prepare_rag_input(query, use_graph)
    llm = rag_input["llm"]
    messages = rag_input["messages"]
    
    logger.info("Mengirimkan prompt ke LLM (Sync)...")
    
    # 2. Generate jawaban
    try:
        response = invoke_with_retry(llm, messages)
        content = response.content
        
        # Ekstrak teks jika respon berupa list of blocks (rich response format)
        if isinstance(content, list):
            text_parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    text_parts.append(block.get("text", ""))
                elif isinstance(block, str):
                    text_parts.append(block)
            answer = "".join(text_parts)
        else:
            answer = content
            
        logger.info("Jawaban berhasil digenerate oleh LLM.")
    except Exception as e:
        logger.error(f"Gagal memanggil LLM: {e}")
        answer = f"Maaf, terjadi kesalahan saat menghubungi model AI. Detail error: {e}"
        
    return {
        "query": query,
        "search_query": rag_input["search_query"],
        "answer": answer,
        "graph_context": rag_input["graph_context"],
        "retrieved_context": rag_input["retrieved_context"],
        "source_documents": rag_input["source_documents"],
        "use_graph": use_graph
    }


def stream_with_retry(llm, messages, max_retries=3, initial_delay=2.0):
    """
    Memanggil LLM dengan mekanisme coba ulang otomatis (retry) untuk streaming.
    Mengembalikan iterator token/teks yang siap dikonsumsi st.write_stream().
    """
    delay = initial_delay
    for i in range(max_retries):
        try:
            # Panggil stream()
            stream_iter = llm.stream(messages)
            
            # Coba ambil item pertama untuk verifikasi koneksi/API key/quota
            first_chunk = next(stream_iter)
            
            # Helper generator untuk memancarkan first_chunk dan sisa chunk lainnya
            def generator_helper():
                # Emit first chunk content
                content = first_chunk.content
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            yield block.get("text", "")
                        elif isinstance(block, str):
                            yield block
                else:
                    yield content
                    
                # Emit remaining chunks
                for chunk in stream_iter:
                    chunk_content = chunk.content
                    if isinstance(chunk_content, list):
                        for block in chunk_content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                yield block.get("text", "")
                            elif isinstance(block, str):
                                yield block
                    else:
                        yield chunk_content
            
            return generator_helper()
        except StopIteration:
            # Jika iterator kosong sejak awal
            def empty_gen():
                yield ""
            return empty_gen()
        except Exception as e:
            err_str = str(e).lower()
            if _is_retryable_error(err_str):
                if i < max_retries - 1:
                    logger.warning(
                        f"⚠️ Batas kecepatan/kuota API terlampaui saat streaming. "
                        f"Menunggu {delay} detik sebelum mencoba kembali (Percobaan {i+1}/{max_retries})..."
                    )
                    time.sleep(delay)
                    delay *= 2.0
                    continue
            raise e



