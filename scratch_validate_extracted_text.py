import os
from pathlib import Path

DATA_RAW_DIR = Path("data/raw")
DATA_PROCESSED_DIR = Path("data/processed")

pdf_files = sorted(DATA_RAW_DIR.glob("*.pdf"))

print(f"{'Filename':<70} | {'PDF Size (KB)':<13} | {'Txt Chars':<10} | {'Chars/KB':<8} | {'Status':<15}")
print("-" * 125)

empty_count = 0
very_small_count = 0
ok_count = 0

results = []

for pdf_path in pdf_files:
    pdf_size_kb = pdf_path.stat().st_size / 1024
    txt_filename = pdf_path.stem + ".txt"
    txt_path = DATA_PROCESSED_DIR / txt_filename
    
    char_count = 0
    status = "Missing/Failed"
    
    if txt_path.exists():
        with open(txt_path, 'r', encoding='utf-8') as f:
            content = f.read()
            char_count = len(content)
            
        ratio = char_count / pdf_size_kb if pdf_size_kb > 0 else 0
        
        if char_count == 0:
            status = "Empty Text"
            empty_count += 1
        elif char_count < 1000 and pdf_size_kb > 100:  # Large PDF but very small text
            status = "Scanned? (Low text)"
            very_small_count += 1
        else:
            status = "OK"
            ok_count += 1
    else:
        empty_count += 1
        ratio = 0
        
    results.append({
        "name": pdf_path.name,
        "pdf_size": pdf_size_kb,
        "chars": char_count,
        "ratio": ratio,
        "status": status
    })

# Print top 40 files sorted by lowest ratio
results_sorted = sorted(results, key=lambda x: x["ratio"])
for r in results_sorted[:40]:
    print(f"{r['name'][:68]:<70} | {r['pdf_size']:13.1f} | {r['chars']:10d} | {r['ratio']:8.2f} | {r['status']:<15}")

print("-" * 125)
print(f"Summary:")
print(f"  Total PDFs: {len(pdf_files)}")
print(f"  OK Text   : {ok_count}")
print(f"  Scanned/Low text: {very_small_count}")
print(f"  Failed/Empty    : {empty_count}")
