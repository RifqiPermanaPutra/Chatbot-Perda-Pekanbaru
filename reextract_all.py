"""
Re-extract semua PDF dengan cleaner yang sudah diperbaiki.
Overwrite file .txt yang ada di data/processed/.
"""
import os
import sys
import time
from pathlib import Path

# Setup path
sys.path.insert(0, str(Path(__file__).parent))
from src.data_processing.pdf_extractor import extract_text_from_pdf, clean_text
from config import DATA_RAW_DIR, DATA_PROCESSED_DIR

def main():
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(DATA_RAW_DIR.glob("*.pdf"))
    print(f"Ditemukan {len(pdf_files)} file PDF di {DATA_RAW_DIR}")
    print("=" * 70)

    stats = {"berhasil": 0, "gagal": 0, "total": len(pdf_files)}
    failed_files = []
    start_time = time.time()

    for idx, pdf_path in enumerate(pdf_files, 1):
        txt_filename = pdf_path.stem + ".txt"
        txt_path = DATA_PROCESSED_DIR / txt_filename

        print(f"[{idx:3d}/{stats['total']}] {pdf_path.name[:80]}...", end=" ", flush=True)

        text = extract_text_from_pdf(str(pdf_path))

        if text and len(text.strip()) > 50:
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(text)
            print(f"OK ({len(text):,} chars)")
            stats["berhasil"] += 1
        else:
            print("GAGAL (empty/too short)")
            stats["gagal"] += 1
            failed_files.append(pdf_path.name)

    elapsed = time.time() - start_time
    print("\n" + "=" * 70)
    print(f"SELESAI dalam {elapsed:.1f} detik")
    print(f"  Berhasil : {stats['berhasil']}")
    print(f"  Gagal    : {stats['gagal']}")

    if failed_files:
        print(f"\nFile yang gagal:")
        for f in failed_files:
            print(f"  - {f}")

    # Quick quality check on a few files
    print("\n" + "=" * 70)
    print("SPOT-CHECK setelah re-extract:")
    import random
    random.seed(42)
    txt_files = sorted(DATA_PROCESSED_DIR.glob("*.txt"))
    samples = random.sample(list(txt_files), min(5, len(txt_files)))
    for txt_path in samples:
        with open(txt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        # Check for common noise patterns that should be gone
        noise_count = 0
        for pattern in ['PEI(ANBARU', 'TE!5TANG', 'PERATURAIT', 'FFrrt', 'ITALIKOTA', '2O2']:
            noise_count += content.count(pattern)
        status = "BERSIH" if noise_count == 0 else f"MASIH ADA NOISE ({noise_count}x)"
        print(f"  [{status}] {txt_path.name[:70]}")

if __name__ == "__main__":
    main()
