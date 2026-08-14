# -*- coding: utf-8 -*-
"""
Nilai (judge) jawaban RAG yang SUDAH tersimpan tanpa men-generate ulang.

Memisahkan dua fase RAGAS:
  1) generate jawaban (lambat, pakai nemotron) — hasilnya disimpan di
     eval_results_*.json (kunci "details").
  2) penilaian juri (fase ini) — bisa diulang/di-tuning cepat tanpa mengulang
     generate, karena jawaban tidak bergantung pada juri.

Pakai:
  python judge_saved.py <input_details.json> <output_scores.json>
"""
import json
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
logging.basicConfig(level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s")

from src.evaluation.ragas_eval import get_judge_llm, JUDGE_MODEL_NVIDIA
from src.rag.embeddings import get_embedding_function


def judge_details(details, label=""):
    from ragas import SingleTurnSample, EvaluationDataset, evaluate
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.metrics import (
        Faithfulness, ResponseRelevancy,
        LLMContextPrecisionWithReference, LLMContextRecall,
    )
    from ragas.run_config import RunConfig

    samples = [
        SingleTurnSample(
            user_input=x["question"], response=x["answer"],
            retrieved_contexts=x["contexts"], reference=x["ground_truth"],
        )
        for x in details
    ]
    ds = EvaluationDataset(samples=samples)
    judge = get_judge_llm()
    print(f"[{label}] Menilai {len(samples)} jawaban dgn juri {JUDGE_MODEL_NVIDIA} ...")
    t0 = time.time()
    res = evaluate(
        dataset=ds,
        metrics=[Faithfulness(), ResponseRelevancy(),
                 LLMContextPrecisionWithReference(), LLMContextRecall()],
        llm=LangchainLLMWrapper(judge),
        embeddings=LangchainEmbeddingsWrapper(get_embedding_function()),
        run_config=RunConfig(timeout=240, max_retries=8, max_wait=60, max_workers=3),
    )
    df = res.to_pandas()
    scores, nan_count = {}, {}
    for col in ("faithfulness", "answer_relevancy",
                "llm_context_precision_with_reference", "context_recall"):
        if col in df.columns:
            scores[col] = round(float(df[col].dropna().mean()), 4)
            nan_count[col] = int(df[col].isna().sum())
    print(f"[{label}] Selesai {time.time()-t0:.0f}s. NaN/metrik: {nan_count}")
    return scores, nan_count, df


def main():
    inp = Path(sys.argv[1])
    out = Path(sys.argv[2])
    data = json.load(open(inp, encoding="utf-8"))
    details = data["details"] if isinstance(data, dict) and "details" in data else data
    label = inp.stem
    scores, nan_count, df = judge_details(details, label=label)

    print(f"\n=== SKOR {label} ===")
    for k, v in scores.items():
        print(f"  {k:38s}: {v}   (NaN: {nan_count.get(k,0)}/{len(details)})")

    out_data = {"scores": scores, "nan_count": nan_count,
                "n": len(details), "judge_model": JUDGE_MODEL_NVIDIA,
                "details": details}
    json.dump(out_data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\nDisimpan ke {out}")


if __name__ == "__main__":
    main()
