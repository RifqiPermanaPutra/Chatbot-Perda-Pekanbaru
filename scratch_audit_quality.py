"""
Audit mendalam: cek tanda-tanda OCR/konversi buruk yang lolos filter dasar.
- Banyak baris sangat pendek berturut-turut
- Kata-kata terpotong antar baris  
- Karakter noise stempel/paraf
- Spasi berlebihan di tengah kata
- Angka/huruf acak
"""
import os
import re

processed_dir = "data/processed"
txt_files = sorted([f for f in os.listdir(processed_dir) if f.endswith('.txt')])

problems = []

for fname in txt_files:
    filepath = os.path.join(processed_dir, fname)
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    lines = content.split('\n')
    issues = []
    
    # 1. Check for excessive very short lines (< 5 chars, excluding empty)
    non_empty = [l for l in lines if l.strip()]
    short_lines = [l for l in non_empty if len(l.strip()) < 5]
    short_ratio = len(short_lines) / max(len(non_empty), 1)
    if short_ratio > 0.25:
        issues.append(f"baris pendek: {short_ratio:.0%}")
    
    # 2. Check for words split across lines (word-\n continuation)
    hyphenated = len(re.findall(r'\w-\s*$', content, re.MULTILINE))
    if hyphenated > 10:
        issues.append(f"kata terpotong: {hyphenated}x")
    
    # 3. Check for noise patterns (stempel, paraf residue)
    noise_patterns = re.findall(r'[yY][aA]\b|\bLye\b|\bAfr\b|\bAyt\b|[A-Z]{1,2}\d{1,2}[A-Z]', content)
    if len(noise_patterns) > 5:
        issues.append(f"noise stempel: {len(noise_patterns)}x")
    
    # 4. Check for excessive whitespace within words
    space_in_word = re.findall(r'[a-z]\s{2,}[a-z]', content)
    if len(space_in_word) > 10:
        issues.append(f"spasi berlebih: {len(space_in_word)}x")
    
    # 5. Check for random single characters scattered
    random_chars = re.findall(r'(?:^|\n)\s*[a-zA-Z]\s*(?:\n|$)', content)
    if len(random_chars) > 5:
        issues.append(f"karakter acak: {len(random_chars)}x")
    
    # 6. Check if content has very few complete sentences (period count)
    sentences = content.count('.')
    words = len(content.split())
    if words > 100 and sentences < words / 100:
        issues.append(f"sedikit kalimat utuh")
    
    # 7. Check table-like garbled data (many | or tab characters)
    pipes = content.count('|')
    if pipes > 50:
        issues.append(f"tabel rusak: {pipes} pipes")
    
    if issues:
        problems.append((fname, len(content), issues))

print(f"Total file diaudit: {len(txt_files)}")
print(f"File dengan potensi masalah konversi: {len(problems)}")
print()

if problems:
    for fname, size, issues in problems:
        print(f"  [{size:>6} chars] {fname}")
        print(f"             Issues: {', '.join(issues)}")
        print()
else:
    print("  Tidak ditemukan masalah yang jelas secara otomatis.")

# Show random samples from 5 files to spot-check manually
print("\n" + "=" * 70)
print("SPOT-CHECK: 200 karakter pertama dari 8 file acak")
print("=" * 70)
import random
random.seed(42)
sample_files = random.sample(txt_files, min(8, len(txt_files)))
for fname in sample_files:
    filepath = os.path.join(processed_dir, fname)
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    print(f"\n--- {fname} ---")
    # Show first 300 chars
    print(content[:300].replace('\n', '\\n'))
    print("...")
