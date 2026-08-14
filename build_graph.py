"""
Build Neo4j Knowledge Graph Script - Chatbot Perda Kota Pekanbaru
==================================================================
Script utama untuk membangun Knowledge Graph di Neo4j.
Membaca file taxonomy.json dan perda_metadata.json, kemudian
memasukkan data ke dalam database Neo4j lokal.

Penggunaan:
    python build_graph.py
"""

import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("build_graph.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)

# Tambahkan project root ke sys.path
sys.path.insert(0, str(Path(__file__).parent))

from src.knowledge_graph.graph_builder import build_knowledge_graph

def main():
    print("\n" + "=" * 60)
    print("🕸️  BUILD KNOWLEDGE GRAPH - Chatbot Perda Kota Pekanbaru")
    print("=" * 60)
    
    success = build_knowledge_graph(clear_first=True)
    
    print("\n" + "=" * 60)
    if success:
        print("✅ GRAPH CONSTRUCTION SUCCESSFUL!")
        print("   Database Neo4j Anda telah berhasil dibangun.")
        print("   Anda bisa melihat graf di: http://localhost:7474")
    else:
        print("❌ GRAPH CONSTRUCTION FAILED!")
        print("   Silakan periksa log di atas atau build_graph.log.")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()
