"""
Metrics Visualization - Chatbot Perda Kota Pekanbaru
===================================================
Modul untuk memvisualisasikan hasil evaluasi RAGAS.
Menghasilkan diagram batang perbandingan (ablation study)
antara Graph-RAG vs Standard RAG untuk kebutuhan penulisan skripsi.
"""

import json
import logging
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import EVALUATION_DIR

logger = logging.getLogger(__name__)

# Konfigurasi gaya visual
sns.set_theme(style="whitegrid")
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Inter', 'DejaVu Sans', 'Arial']

def load_scores(results_path: Path) -> Dict[str, float]:
    """Memuat skor rata-rata dari file JSON hasil evaluasi."""
    if not results_path.exists():
        logger.warning(f"File hasil evaluasi tidak ditemukan: {results_path}")
        return {}
        
    try:
        with open(results_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get("scores", {})
    except Exception as e:
        logger.error(f"Gagal memuat skor dari {results_path}: {e}")
        return {}

def plot_ablation_study(
    graph_json: str = "eval_results_graph.json",
    standard_json: str = "eval_results_standard.json",
    output_img: str = "ablation_study.png"
):
    """
    Menggambar diagram perbandingan performa antara Graph-RAG vs Standard RAG.
    """
    graph_path = EVALUATION_DIR / graph_json
    standard_path = EVALUATION_DIR / standard_json
    output_path = EVALUATION_DIR / output_img
    
    # Ambil skor
    graph_scores = load_scores(graph_path)
    standard_scores = load_scores(standard_path)
    
    if not graph_scores:
        logger.error("Gagal melakukan plotting: Skor Graph-RAG tidak tersedia. "
                     "Jalankan dulu evaluasi: python -m src.evaluation.ragas_eval")
        return

    # PENTING: jangan pernah mensimulasikan skor Standard RAG untuk skripsi.
    # Bila file hasil Standard RAG belum ada, plot hanya Graph-RAG dan beri peringatan.
    plot_comparison = bool(standard_scores)
    if not plot_comparison:
        logger.warning(
            "File hasil Standard RAG (%s) tidak ditemukan. Grafik hanya menampilkan Graph-RAG. "
            "Untuk perbandingan riil, jalankan run_full_comparison() di ragas_eval.py.",
            standard_json,
        )

    # Transform data ke format DataFrame untuk Seaborn
    metrics_list = list(graph_scores.keys())
    data = []
    
    for metric in metrics_list:
        data.append({
            "Metrik": metric.replace("_", " ").title(),
            "Skor": graph_scores.get(metric, 0),
            "Metode": "Graph-Augmented RAG (Neo4j + Chroma)"
        })
        if plot_comparison:
            data.append({
                "Metrik": metric.replace("_", " ").title(),
                "Skor": standard_scores.get(metric, 0),
                "Metode": "Standard RAG (Hanya Chroma)"
            })
        
    import pandas as pd
    df = pd.DataFrame(data)
    
    # Mulai Plotting
    plt.figure(figsize=(10, 6))
    
    # Warna Khas Pekanbaru/Riau (Biru Tua & Emas/Kuning)
    colors = ["#1a365d", "#d4a843"]
    
    ax = sns.barplot(
        data=df,
        x="Metrik",
        y="Skor",
        hue="Metode",
        palette=colors
    )
    
    # Kustomisasi plot
    plt.title("Ablation Study: Perbandingan Kinerja Retrieval\n(Evaluasi RAGAS)", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Metrik Evaluasi", fontsize=12, labelpad=10)
    plt.ylabel("Nilai Rata-rata (0 - 1)", fontsize=12, labelpad=10)
    plt.ylim(0, 1.1)
    
    # Tambahkan label nilai di atas batang diagram
    for p in ax.patches:
        height = p.get_height()
        if height > 0:
            ax.annotate(
                f'{height:.3f}',
                (p.get_x() + p.get_width() / 2., height),
                ha='center',
                va='bottom',
                fontsize=10,
                fontweight='semibold',
                xytext=(0, 3),
                textcoords='offset points'
            )
            
    plt.legend(loc="lower right")
    plt.tight_layout()
    
    # Simpan gambar
    plt.savefig(output_path, dpi=300)
    plt.close()
    logger.info(f"📊 Diagram perbandingan berhasil disimpan ke: {output_path}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    print("=" * 60)
    print("Metrics Visualization - Chatbot Perda Pekanbaru")
    print("=" * 60)
    
    # Jalankan plotting
    plot_ablation_study()
    print("Selesai.")
