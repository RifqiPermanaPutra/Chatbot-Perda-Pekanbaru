import os
from pathlib import Path
from src.data_processing.pdf_extractor import extract_text_from_pdf

DATA_RAW_DIR = Path("data/raw")
DATA_PROCESSED_DIR = Path("data/processed")

representative_pdf_names = [
    "PERDA NO 2 TAHUN 2022 TENTANG RETRIBUSI PELAYANAN PERSAMPAHAN, KEBERSIHAN.pdf",
    "PERDA NO 7 TAHUN 2024 KAWASAN TANPA ROKOK v2.pdf",
    "PERDA NO 1 TAHUN 2022 TENTANG PENDIRIAN BADAN USAHA MILIK DAERAH PT. TRANSPORTASI PEKANBARU MADANI (PERSERODA).pdf",
    "PERDA NO 1 TAHUN 2024 TENTANG PDRD.pdf",
    "PERDA NOMOR 2 TAHUN 2021 TENTANG PENDIDIKAN DINIYAH NONFORMAL.pdf",
    "PERWA NO 12 TAHUN 2023 JAMINAN KESEHATAN PEKERJA BUKAN PENERIMA UPAH DAN BUKAN.pdf"
]

print("Starting re-extraction of representative PDFs with new clean_text filter...")
for pdf_name in representative_pdf_names:
    pdf_path = DATA_RAW_DIR / pdf_name
    txt_name = pdf_path.stem + ".txt"
    txt_path = DATA_PROCESSED_DIR / txt_name
    
    if pdf_path.exists():
        print(f"\nProcessing: {pdf_name}")
        # Extract text using our updated module
        text = extract_text_from_pdf(str(pdf_path))
        
        if text:
            # Overwrite the processed txt file
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"  Successfully wrote cleaned text to {txt_name} ({len(text)} characters)")
        else:
            print(f"  FAILED to extract text for {pdf_name}")
    else:
        print(f"  File not found: {pdf_name}")
