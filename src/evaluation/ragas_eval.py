"""
RAGAS Evaluation Runner - Chatbot Perda Kota Pekanbaru
======================================================
Modul untuk mengevaluasi kualitas RAG menggunakan framework RAGAS (>= 0.4.x).
Mengukur 4 metrik utama:
    - Faithfulness           : jawaban setia pada konteks
    - Answer/Response Relevancy: jawaban relevan dengan pertanyaan
    - Context Precision       : konteks yang di-retrieve relevan
    - Context Recall          : semua info yang dibutuhkan ter-retrieve

Judge LLM & embedding memakai provider yang sama dengan aplikasi (lihat config
LLM_PROVIDER / EMBEDDING_PROVIDER). TIDAK ada skor palsu/mock: bila LLM tidak
terkonfigurasi, evaluasi dibatalkan dengan pesan jelas agar hasil skripsi valid.
"""

import sys
import types
from pathlib import Path

# ------------------------------------------------------------------
# Kompatibilitas: ragas 0.4.x mengimpor ChatVertexAI dari lokasi lama
# (langchain_community.chat_models.vertexai) yang sudah dihapus di
# langchain-community 1.x. Kita sediakan stub sebelum ragas diimpor.
# Kita tidak memakai Vertex AI, jadi stub kosong sudah cukup.
# ------------------------------------------------------------------
if "langchain_community.chat_models.vertexai" not in sys.modules:
    try:  # kalau ternyata modul asli ada, pakai itu
        import langchain_community.chat_models.vertexai  # noqa: F401
    except Exception:
        _stub = types.ModuleType("langchain_community.chat_models.vertexai")

        class ChatVertexAI:  # stub minimal, tidak digunakan
            pass

        _stub.ChatVertexAI = ChatVertexAI
        sys.modules["langchain_community.chat_models.vertexai"] = _stub

import os
import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.rag.chain import run_rag_chain
from src.rag.embeddings import get_embedding_function
from src.rag.generator import get_llm, MockChatModel
from config import EVALUATION_DIR

logger = logging.getLogger(__name__)


# Jumlah pertanyaan yang diproses BERSAMAAN saat mengumpulkan jawaban RAG.
# Di-set 1 (SEKUENSIAL): endpoint NVIDIA gratis punya rate-limit ketat, dan
# paralelisasi (mis. 4) memicu error 429 beruntun sehingga sebagian jawaban
# gagal digenerate dan jadi teks "Maaf, terjadi kesalahan" (dinilai 0 oleh
# RAGAS → skor anjlok). Generasi 1-per-1 lebih lambat tetapi bebas error;
# beban berat penilaian (ratusan panggilan) sudah dialihkan ke juri Gemini.
COLLECT_MAX_WORKERS = 1


def _collect_rag_outputs(eval_data: List[Dict], use_graph: bool):
    """Jalankan RAG chain untuk setiap pertanyaan (paralel terbatas), kembalikan
    sample RAGAS + detail mentah — urutan hasil tetap sama dengan eval_data."""
    from ragas import SingleTurnSample

    total = len(eval_data)
    results = [None] * total
    done_count = 0
    lock = threading.Lock()

    # Pre-warm singleton ChromaDB & LLM di thread utama SEBELUM thread bercabang,
    # agar tidak ada race pada pembuatan client saat 4 pertanyaan diproses paralel.
    from src.rag.embeddings import get_embedding_function
    from src.rag.vector_store import get_vector_store
    from src.rag.generator import get_llm
    get_llm()
    get_vector_store(get_embedding_function())

    def _run_one(idx_item):
        idx, item = idx_item
        question = item["question"]
        rag_output = run_rag_chain(query=question, use_graph=use_graph)
        contexts = [doc.page_content for doc in rag_output["source_documents"]]
        return idx, question, item["ground_truth"], rag_output["answer"], contexts

    with ThreadPoolExecutor(max_workers=COLLECT_MAX_WORKERS) as executor:
        futures = [executor.submit(_run_one, (idx, item)) for idx, item in enumerate(eval_data)]
        for future in as_completed(futures):
            idx, question, ground_truth, answer, contexts = future.result()
            results[idx] = (question, ground_truth, answer, contexts)
            with lock:
                done_count += 1
                logger.info(f"[{done_count}/{total}] (graph={use_graph}) Selesai: {question}")

    samples, details = [], []
    for question, ground_truth, answer, contexts in results:
        samples.append(
            SingleTurnSample(
                user_input=question,
                response=answer,
                retrieved_contexts=contexts,
                reference=ground_truth,
            )
        )
        details.append(
            {
                "question": question,
                "answer": answer,
                "contexts": contexts,
                "ground_truth": ground_truth,
            }
        )

    return samples, details


# Model JURI RAGAS: instruct CEPAT & non-reasoning. Generator chatbot memakai
# nvidia/llama-3.3-nemotron-super-49b-v1 yang merupakan model REASONING (berpikir
# panjang sebelum menjawab) — bagus untuk menyusun jawaban, tetapi BURUK sebagai
# juri: lambat (~70 dtk/penilaian) dan sering timeout pada metrik faithfulness
# (yang butuh banyak sub-panggilan), sehingga sampel dinilai 0/NaN dan skor
# anjlok PALSU. Juri diarahkan ke model instruct cepat agar penilaian andal.
JUDGE_MODEL_NVIDIA = os.getenv("RAGAS_JUDGE_MODEL", "meta/llama-3.1-70b-instruct")


def get_judge_llm():
    """
    LLM JURI untuk RAGAS. Default: model NVIDIA instruct cepat (bukan generator
    nemotron-super yang reasoning & lambat). Boleh beda dari model yang dinilai —
    praktik lazim "LLM-as-a-judge". Set RAGAS_JUDGE=gemini utk juri Gemini.
    """
    import os as _os
    from config import NVIDIA_API_KEY, TEMPERATURE

    if _os.getenv("RAGAS_JUDGE", "nvidia").lower() == "gemini":
        from config import GEMINI_API_KEY
        from langchain_google_genai import ChatGoogleGenerativeAI
        if GEMINI_API_KEY and not GEMINI_API_KEY.startswith("your_"):
            return ChatGoogleGenerativeAI(
                model="gemini-2.5-flash-lite",
                google_api_key=GEMINI_API_KEY, temperature=0.0,
            )
        return None

    from langchain_nvidia_ai_endpoints import ChatNVIDIA
    if not NVIDIA_API_KEY or NVIDIA_API_KEY.startswith("nvapi-your"):
        return None
    return ChatNVIDIA(
        model=JUDGE_MODEL_NVIDIA,
        nvidia_api_key=NVIDIA_API_KEY,
        temperature=0.0,   # juri harus deterministik
        max_tokens=1024,
        # timeout PENDEK (30s): endpoint free-tier NVIDIA sesekali "hang".
        # Dengan timeout panjang, 1 panggilan hang memblokir lama sebelum retry
        # (bikin ~455 dtk/item). Timeout pendek → panggilan hang gagal cepat lalu
        # di-retry di koneksi baru yang biasanya sukses <2 dtk.
        timeout=30,
    )


def run_evaluation(use_graph: bool = True, output_filename: str = "eval_results.json") -> Dict:
    """
    Menjalankan evaluasi RAGAS riil (bukan mock) dan menyimpan hasilnya.

    Returns dict berisi {"scores": {...}, "details": [...]} atau {} bila gagal.
    """
    logger.info(f"Memulai evaluasi RAGAS (use_graph={use_graph})...")

    # 1. Load dataset ground-truth
    dataset_path = EVALUATION_DIR / "eval_dataset.json"
    if not dataset_path.exists():
        logger.error(f"Dataset evaluasi tidak ditemukan di: {dataset_path}")
        return {}

    with open(dataset_path, "r", encoding="utf-8") as f:
        eval_data = json.load(f)
    logger.info(f"Ditemukan {len(eval_data)} pertanyaan dalam dataset evaluasi.")

    # 2a. Generator jawaban (chatbot) = NVIDIA — pastikan bukan mock
    llm = get_llm()
    if isinstance(llm, MockChatModel):
        logger.error(
            "LLM generator belum terkonfigurasi (MockChatModel). Evaluasi dibatalkan. "
            "Isi NVIDIA_API_KEY yang valid di .env lalu ulangi."
        )
        return {}

    # 2b. Juri RAGAS = model INSTRUCT CEPAT (bukan generator nemotron-super yang
    #     reasoning & lambat). Generator nemotron berpikir panjang → sebagai juri
    #     ia lambat & sering timeout pada faithfulness sehingga skor anjlok PALSU.
    #     Juri instruct cepat menilai andal. Fallback ke generator bila juri gagal.
    judge_llm = get_judge_llm()
    if judge_llm is None:
        logger.warning("Juri khusus gagal dibuat; memakai LLM generator sebagai juri (lebih lambat).")
        judge_llm = llm
    else:
        logger.info(f"Juri RAGAS memakai model instruct cepat: {JUDGE_MODEL_NVIDIA}")

    embeddings = get_embedding_function()

    # 3. Kumpulkan jawaban RAG untuk tiap pertanyaan
    samples, details = _collect_rag_outputs(eval_data, use_graph)

    # 4. Susun dataset RAGAS & metrik
    from ragas import EvaluationDataset, evaluate
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.metrics import (
        Faithfulness,
        ResponseRelevancy,
        LLMContextPrecisionWithReference,
        LLMContextRecall,
    )
    from ragas.run_config import RunConfig

    dataset = EvaluationDataset(samples=samples)
    ragas_llm = LangchainLLMWrapper(judge_llm)  # juri = Gemini
    ragas_emb = LangchainEmbeddingsWrapper(embeddings)

    metrics = [
        Faithfulness(),
        ResponseRelevancy(),
        LLMContextPrecisionWithReference(),
        LLMContextRecall(),
    ]

    logger.info("Mengirimkan dataset ke RAGAS untuk kalkulasi metrik...")
    try:
        result = evaluate(
            dataset=dataset,
            metrics=metrics,
            llm=ragas_llm,
            embeddings=ragas_emb,
            # Juri = model instruct CEPAT (llama-3.1-70b, ~1-2 dtk/panggilan).
            # workers=3: sedikit paralel utk MENYEMBUNYIKAN latensi retry 429 —
            # saat 1 panggilan menunggu ulang, 2 lainnya jalan (workers=1 justru
            # memblokir serial → 148 dtk/item). max_wait moderat (60s) agar retry
            # tak menahan antrean terlalu lama. Kombinasi ini menjaga throughput
            # ~20-30 dtk/item sekaligus menekan sampel gagal (NaN).
            run_config=RunConfig(timeout=240, max_retries=8, max_wait=60, max_workers=3),
        )
    except Exception as e:
        logger.error(f"Gagal menjalankan evaluasi RAGAS: {e}")
        return {}

    # 5. Hitung skor rata-rata per metrik dari hasil per-sample
    scores: Dict[str, float] = {}
    try:
        df = result.to_pandas()
        for m in metrics:
            col = m.name
            if col in df.columns:
                # abaikan nilai NaN (mis. metrik gagal pada sample tertentu)
                scores[col] = round(float(df[col].dropna().mean()), 4)
    except Exception as e:
        logger.warning(f"Gagal mengekstrak skor dari hasil RAGAS: {e}")
        # fallback: coba representasi dict bawaan
        try:
            scores = {k: round(float(v), 4) for k, v in dict(result).items()}
        except Exception:
            scores = {}

    output_data = {"scores": scores, "use_graph": use_graph, "details": details}

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    out_path = EVALUATION_DIR / output_filename
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    logger.info(f"✅ Evaluasi selesai! Hasil disimpan ke {out_path}")
    return output_data


def run_full_comparison() -> Dict:
    """
    Ablation study RIIL: jalankan evaluasi dua kali — dengan Neo4j (Graph-RAG)
    dan tanpa Neo4j (Standard RAG) — untuk perbandingan yang jujur di skripsi.
    """
    results = {}
    logger.info("=== Evaluasi 1/2: Graph-Augmented RAG (Neo4j + Chroma) ===")
    results["graph"] = run_evaluation(use_graph=True, output_filename="eval_results_graph.json")
    logger.info("=== Evaluasi 2/2: Standard RAG (Chroma saja) ===")
    results["standard"] = run_evaluation(use_graph=False, output_filename="eval_results_standard.json")
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    print("=" * 60)
    print("RAGAS Evaluation Runner - Chatbot Perda Pekanbaru")
    print("=" * 60)
    print("TIPS: RAGAS memanggil LLM judge berkali-kali. Endpoint LLM gratis")
    print("      (mis. NVIDIA llama-3.1-70b) bisa lambat/timeout. Jika perlu,")
    print("      pakai judge lebih cepat (LLM_PROVIDER=gemini) atau kurangi")
    print("      jumlah pertanyaan saat uji coba.")
    print("=" * 60)

    all_results = run_full_comparison()

    for label, res in all_results.items():
        print(f"\nSkor {label.upper()} RAG:")
        if res and res.get("scores"):
            for metric, val in res["scores"].items():
                print(f"  - {metric:38s}: {val:.4f}")
        else:
            print("  (tidak ada skor — cek log; pastikan API key LLM valid)")
    print("=" * 60)
