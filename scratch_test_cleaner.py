import re
from pathlib import Path

def clean_extracted_text(text: str) -> str:
    lines = text.split("\n")
    cleaned_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        if not line:
            cleaned_lines.append("")
            i += 1
            continue
            
        # Skip lines containing only typical OCR symbols and junk
        junk_patterns = [
            r'^[\W_]+$',              # Only non-alphanumeric characters (like _, \, /, -, etc.)
            r'^[\\/]?\s*[a-zA-Z]\s*[\\/]$',  # e.g., "u\fli", "g u\fli"
            r'^[\\/]\s*\w*$',          # Starts with slash and small word
            r'^\w*\s*[\\/]$',          # Ends with slash
            r'^\(\s*\)\s*$',           # Empty parenthesis
            r'^[a-zA-Z\d]\s*[\\/]\s*[a-zA-Z\d]$', # Letter slash letter
        ]
        
        is_junk = False
        for pattern in junk_patterns:
            if re.match(pattern, line):
                is_junk = True
                break
                
        # Very short lines (<= 4 chars) that are just random letters and/or digits
        # Excluding common legal abbreviations or list items like "a.", "1.", "I.", "h."
        if len(line) <= 4 and not line.endswith(".") and not line.endswith(")") and not line.startswith("("):
            if line.isdigit():
                is_junk = True  # Page number on a single line
            elif re.match(r'^[a-zA-Z]+$', line):
                # Check if it's a known short word
                if line.lower() not in ["dan", "atau", "yang", "bab", "hak", "pasal", "dari"]:
                    is_junk = True
            elif re.match(r'^[\W_a-zA-Z\d]+$', line):
                is_junk = True
                
        # Specific patterns seen in Indonesian perda:
        if re.match(r'^=\s*\d+\s*=$', line) or re.match(r'^=\s*\d+\s*\)=*$', line) or re.match(r'^=\d+<+$', line):
            is_junk = True
        if line.lower() in ["paraf", "salinan", "ttd", "paraf/"]:
            is_junk = True
            
        if is_junk:
            i += 1
            continue
            
        # Combine split section lines
        if line.lower() == "pasal" and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if next_line.isdigit():
                line = f"Pasal {next_line}"
                i += 1  # consume next line
        elif line.lower() == "ayat" and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if next_line.startswith("(") or next_line.isdigit():
                line = f"Ayat {next_line}"
                i += 1
        elif line.lower() == "huruf" and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if len(next_line) == 1 and next_line.isalpha():
                line = f"huruf {next_line}"
                i += 1
                
        # Standardize typos in sections
        line = re.sub(r'Pasa2l\s*(\d+)', r'Pasal \1', line)
        line = re.sub(r'Pasal\s+i1', 'Pasal 11', line, flags=re.IGNORECASE)
        line = re.sub(r'Pasal\s+l1', 'Pasal 11', line, flags=re.IGNORECASE)
        line = re.sub(r'Pasal\s+l\s*(\d+)', r'Pasal \1', line, flags=re.IGNORECASE)
        line = re.sub(r'Pasal\s+(\d+)\s+(\d+)', r'Pasal \1', line)
        
        # Replace other obvious typos
        line = re.sub(r'\bUndanx\b', 'Undang', line, flags=re.IGNORECASE)
        line = re.sub(r'\boberdasarkan\b', 'berdasarkan', line, flags=re.IGNORECASE)
        line = re.sub(r'\b_spertimbangan\b', 'pertimbangan', line, flags=re.IGNORECASE)
        line = re.sub(r'\bperatutan\b', 'peraturan', line, flags=re.IGNORECASE)
        line = re.sub(r'\bperubatihan\b', 'perubahan', line, flags=re.IGNORECASE)
        line = re.sub(r'\bmenetapakan\b', 'menetapkan', line, flags=re.IGNORECASE)
        
        cleaned_lines.append(line)
        i += 1
        
    cleaned_text = "\n".join(cleaned_lines)
    cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
    
    return cleaned_text.strip()

# Path to the specific file
file_path = Path("data/processed/PERWA NO 38 TAHUN TENTANG 2024 PETUNJUK TEKNIS PELAKSANAAN INVENTARISASI BARANG MILIK DAERAH.txt")

with open(file_path, "r", encoding="utf-8") as f:
    original_text = f.read()

cleaned_text = clean_extracted_text(original_text)

# Save to scratch folder for comparison
scratch_path = Path("C:/Users/LENOVO/.gemini/antigravity-ide/brain/9d68a0a4-ce52-448b-b621-65d864efe900/scratch/PERWA_38_cleaned.txt")
scratch_path.parent.mkdir(parents=True, exist_ok=True)
with open(scratch_path, "w", encoding="utf-8") as f:
    f.write(cleaned_text)

print("CLEANING LOG - BEFORE VS AFTER (First 60 lines of cleaned text):")
print("-" * 60)
lines = cleaned_text.split("\n")
for idx, line in enumerate(lines[:60], 1):
    print(f"{idx:2d}: {line}")
