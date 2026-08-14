import chromadb
import json

client = chromadb.PersistentClient(path="chroma_db")
col = client.get_collection("perda_pekanbaru")

all_results = col.get(include=["metadatas"])
docs = {}
for m in all_results["metadatas"]:
    pid = m.get("perda_id", "?")
    if pid not in docs:
        docs[pid] = {
            "judul": m.get("judul", "N/A"),
            "source_file": m.get("source_file", "N/A"),
            "jenis": m.get("jenis", "N/A"),
            "chunks": 0
        }
    docs[pid]["chunks"] += 1

print(f"=== DOKUMEN YANG SUDAH TER-INDEX DI CHROMADB ===")
print(f"Total: {len(docs)} dokumen, {col.count()} chunks\n")
for pid in sorted(docs.keys()):
    d = docs[pid]
    print(f"  [{pid}] ({d['chunks']} chunks)")
    print(f"    Judul: {d['judul']}")
    print(f"    Jenis: {d['jenis']} (dari {d['source_file']})")
    print()

# Count total processed text files
import os
processed_dir = "data/processed"
txt_files = [f for f in os.listdir(processed_dir) if f.endswith('.txt')]
print(f"=== TOTAL FILE TEKS DI data/processed/ ===")
print(f"Total: {len(txt_files)} file .txt")
print(f"\n=== BELUM TER-INDEX: {len(txt_files) - len(docs)} dokumen ===")
