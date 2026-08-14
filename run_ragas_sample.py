"""
Runner evaluasi RAGAS pada sub-sampel (N=8) untuk mendapatkan hasil yang
representatif dalam waktu yang wajar (endpoint LLM gratis membatasi throughput).
Menggunakan fungsi yang SAMA persis dengan src/evaluation/ragas_eval.py,
hanya dataset sumbernya diarahkan ke eval_dataset_sample8.json.
"""
import json
import logging
import shutil
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

from config import EVALUATION_DIR
import src.evaluation.ragas_eval as ev

# Timpa sementara eval_dataset.json dengan sampel 8 (asli sudah di-backup)
orig = EVALUATION_DIR / "eval_dataset.json"
backup = EVALUATION_DIR / "eval_dataset_full25_backup.json"
sample = EVALUATION_DIR / "eval_dataset_sample8.json"

if not backup.exists():
    shutil.copy(orig, backup)
shutil.copy(sample, orig)

try:
    results = ev.run_full_comparison()
    for label, res in results.items():
        print(f"\nSkor {label.upper()} RAG (N=8):")
        if res and res.get("scores"):
            for metric, val in res["scores"].items():
                print(f"  - {metric:38s}: {val:.4f}")
        else:
            print("  (tidak ada skor)")
finally:
    # Kembalikan dataset asli (25 soal) setelah selesai
    shutil.copy(backup, orig)
    print("\n[INFO] eval_dataset.json dikembalikan ke versi lengkap (25 soal).")
