import json

with open('data/processed/all_chunks.json', encoding='utf-8') as f:
    chunks = json.load(f)

# Fungsi cek kualitas teks (hitung rasio karakter valid)
def text_quality(text):
    if not text or len(text) == 0:
        return 0
    valid = sum(1 for c in text if c.isalpha() or c.isspace() or c in '.,;:()/')
    return round(valid / len(text), 2)

# Kumpulkan kualitas rata-rata per dokumen
doc_quality = {}
for c in chunks:
    key = c['metadata'].get('judul_perda', '')[:70]
    q = text_quality(c.get('text', ''))
    if key not in doc_quality:
        doc_quality[key] = []
    doc_quality[key].append(q)

# Hitung rata-rata dan sort
avg_quality = {k: round(sum(v)/len(v), 2) for k,v in doc_quality.items()}
sorted_docs = sorted(avg_quality.items(), key=lambda x: x[1], reverse=True)

print("=== DOKUMEN TERBAIK (Kualitas Teks Tertinggi) ===")
for name, score in sorted_docs[:20]:
    stars = "★" * int(score * 5)
    print(f"[{score}] {stars} {name}")

print("\n=== DOKUMEN TERBURUK (PDF Scan/Rusak) ===")
for name, score in sorted_docs[-10:]:
    print(f"[{score}] {name}")
