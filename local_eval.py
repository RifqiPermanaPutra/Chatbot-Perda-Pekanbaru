# -*- coding: utf-8 -*-
"""
Evaluasi RAGAS versi LOKAL (tanpa LLM juri / tanpa API).
=======================================================
Menghitung 4 metrik yang setara definisi RAGAS memakai model LOKAL, sehingga
andal & reproducible tanpa bergantung pada endpoint LLM gratis yang sering
menjatuhkan panggilan:

  - Faithfulness      : setiap kalimat jawaban dianggap "didukung" bila
                        di-ENTAIL oleh salah satu konteks (model NLI multibahasa)
                        ATAU sangat mirip secara embedding (menangkap parafrase/
                        angka yang kadang dilewatkan NLI). Skor = rata-rata.
  - Answer Relevancy  : kesamaan kosinus embedding pertanyaan vs jawaban.
  - Context Precision : relevansi konteks (vs ground truth) berbobot peringkat
                        (average precision) — konteks relevan yang di atas → skor tinggi.
  - Context Recall    : proporsi kalimat ground truth yang tercakup (entail/mirip)
                        oleh gabungan konteks yang di-retrieve.

Model lokal: NLI multibahasa (mDeBERTa-v3 xnli) + embedding multilingual proyek.

Pakai:
  python local_eval.py <input_details.json> <output_scores.json> [label]
"""
import json
import re
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np

# Ambang
ENTAIL_TH = 0.50       # entailment dianggap "didukung"
SIM_SUPPORT_TH = 0.72  # kemiripan embedding tinggi → dianggap didukung (fallback numerik/parafrase)
PRECISION_REL_TH = 0.55  # konteks dianggap relevan thd ground truth

_nli = None
_emb = None


def _get_nli():
    global _nli
    if _nli is None:
        from transformers import pipeline
        _nli = pipeline("text-classification",
                        model="MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
                        top_k=None, truncation=True, max_length=512)
    return _nli


def _get_emb():
    global _emb
    if _emb is None:
        from src.rag.embeddings import get_embedding_function
        _emb = get_embedding_function()
    return _emb


def split_sentences(text: str):
    # buang penanda markdown & label sumber agar kalimat lebih bersih
    text = re.sub(r"\*\*|\*|`|#", "", text)
    text = re.sub(r"\[Dokumen \d+\]", "", text)
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 12]


def cos(a, b):
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / ((np.linalg.norm(a) + 1e-9) * (np.linalg.norm(b) + 1e-9)))


def entail_score(premis, hipotesis):
    r = _get_nli()({"text": premis[:2000], "text_pair": hipotesis[:400]})
    for x in r:
        if x["label"].lower() == "entailment":
            return x["score"]
    return 0.0


def _supported(sent, sent_vec, ctx_texts, ctx_vecs):
    """Sebuah kalimat 'didukung' bila konteks TERBAIK meng-entail-nya (NLI)
    ATAU kemiripan embedding-nya sangat tinggi (fallback parafrase/angka).
    NLI hanya dijalankan pada 2 konteks paling mirip agar muat 512 token & cepat."""
    sims = [cos(sent_vec, cv) for cv in ctx_vecs]
    order = sorted(range(len(sims)), key=lambda i: sims[i], reverse=True)
    if sims and sims[order[0]] >= SIM_SUPPORT_TH:
        return True
    for i in order[:2]:  # cek entailment thd 2 konteks paling relevan saja
        if entail_score(ctx_texts[i], sent) >= ENTAIL_TH:
            return True
    return False


def faithfulness(answer, contexts, emb):
    sents = split_sentences(answer)
    if not sents:
        return np.nan
    if not contexts:
        return 0.0
    ctx_vecs = emb.embed_documents(contexts)
    sent_vecs = emb.embed_documents(sents)
    supported = sum(
        _supported(s, sv, contexts, ctx_vecs) for s, sv in zip(sents, sent_vecs)
    )
    return supported / len(sents)


def answer_relevancy(question, answer, emb):
    # buang bagian "Sumber Referensi/Dokumen" agar menilai inti jawaban
    core = re.split(r"Sumber Referensi|Sumber:|Perda ID:", answer)[0].strip() or answer
    return max(0.0, cos(emb.embed_query(question), emb.embed_query(core)))


def context_precision(contexts, ground_truth, emb):
    if not contexts:
        return 0.0
    gt = emb.embed_query(ground_truth)
    rels = [1 if cos(emb.embed_query(c), gt) >= PRECISION_REL_TH else 0 for c in contexts]
    if sum(rels) == 0:
        return 0.0
    # average precision @k (bobot peringkat, seperti RAGAS context precision)
    num, hits = 0.0, 0
    for i, r in enumerate(rels, 1):
        if r:
            hits += 1
            num += hits / i
    return num / sum(rels)


def context_recall(contexts, ground_truth, emb):
    gt_sents = split_sentences(ground_truth)
    if not gt_sents:
        return np.nan
    if not contexts:
        return 0.0
    ctx_vecs = emb.embed_documents(contexts)
    gt_vecs = emb.embed_documents(gt_sents)
    covered = sum(
        _supported(s, sv, contexts, ctx_vecs) for s, sv in zip(gt_sents, gt_vecs)
    )
    return covered / len(gt_sents)


def evaluate_details(details, label=""):
    emb = _get_emb()
    _get_nli()  # pemanasan
    rows = {"faithfulness": [], "answer_relevancy": [],
            "context_precision": [], "context_recall": []}
    for i, x in enumerate(details, 1):
        q, a = x["question"], x["answer"]
        ctx, gt = x["contexts"], x["ground_truth"]
        is_err = a.startswith(("Maaf", "⚠", "❌"))
        rows["faithfulness"].append(0.0 if is_err else faithfulness(a, ctx, emb))
        rows["answer_relevancy"].append(0.0 if is_err else answer_relevancy(q, a, emb))
        rows["context_precision"].append(context_precision(ctx, gt, emb))
        rows["context_recall"].append(context_recall(ctx, gt, emb))
        print(f"  [{i}/{len(details)}] F={rows['faithfulness'][-1]:.2f} "
              f"AR={rows['answer_relevancy'][-1]:.2f} "
              f"CP={rows['context_precision'][-1]:.2f} "
              f"CR={rows['context_recall'][-1]:.2f}  {q[:45]}")
    scores = {k: round(float(np.nanmean(v)), 4) for k, v in rows.items()}
    return scores, rows


def main():
    inp, out = Path(sys.argv[1]), Path(sys.argv[2])
    label = sys.argv[3] if len(sys.argv) > 3 else inp.stem
    data = json.load(open(inp, encoding="utf-8"))
    details = data["details"] if isinstance(data, dict) and "details" in data else data
    print(f"=== Evaluasi LOKAL: {label} ({len(details)} soal) ===")
    scores, rows = evaluate_details(details, label)
    print(f"\n=== SKOR {label} ===")
    for k, v in scores.items():
        print(f"  {k:20s}: {v}")
    json.dump({"scores": scores, "per_soal": rows, "n": len(details),
               "metode": "local (NLI mDeBERTa-xnli + multilingual embeddings)"},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\nDisimpan ke {out}")


if __name__ == "__main__":
    main()
