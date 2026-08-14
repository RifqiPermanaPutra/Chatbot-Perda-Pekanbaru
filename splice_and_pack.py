# -*- coding: utf-8 -*-
"""Sisipkan bab4_part1/2 + bab5 ke document.xml (fresh unpack), lalu pack ke docx."""
import subprocess
import sys
import os

WORKDIR = r"C:\Users\ASUS ROG\AppData\Local\Temp\claude\D--Project-NLP-Project-NLP\1bcaa900-5cdc-487b-a239-0fad963ee6ef\scratchpad\laporan"
SKILL_DIR = r"C:\Users\ASUS ROG\AppData\Roaming\Claude\local-agent-mode-sessions\skills-plugin\a90dcc83-1f20-42e0-a043-2778ae9962f3\3438a3c7-7f3e-4fa1-a93f-7ee0181d3522\skills\docx"

doc_path = os.path.join(WORKDIR, "unpacked", "word", "document.xml")
content = open(doc_path, encoding="utf-8").read()

new_content_xml = ""
for fn in ["bab4_part1.xml", "bab4_part2.xml", "bab5.xml"]:
    new_content_xml += open(fn, encoding="utf-8").read()

marker = ('<w:t>), guna menguji hipotesis peningkatan relevansi jawaban dan presisi konteks.</w:t>\n'
          '      </w:r>\n    </w:p>')
idx = content.find(marker)
if idx == -1:
    print("ERROR: marker tidak ditemukan, document.xml mungkin sudah tersisipi atau berubah.")
    sys.exit(1)
insert_at = idx + len(marker)

new_doc = content[:insert_at] + new_content_xml + content[insert_at:]
open(doc_path, "w", encoding="utf-8").write(new_doc)
print("Spliced. Panjang dokumen baru:", len(new_doc))

env = os.environ.copy()
env["PYTHONIOENCODING"] = "utf-8"
env["PYTHONUTF8"] = "1"
result = subprocess.run(
    [sys.executable, os.path.join(SKILL_DIR, "scripts", "office", "pack.py"),
     os.path.join(WORKDIR, "unpacked"), os.path.join(WORKDIR, "test_output.docx"),
     "--original", os.path.join(WORKDIR, "laporan.docx")],
    env=env, capture_output=True, text=True, encoding="utf-8"
)
def safe_print(s):
    sys.stdout.buffer.write(s.encode("utf-8", errors="replace"))
    sys.stdout.buffer.write(b"\n")

safe_print(result.stdout[-2000:])
if result.returncode != 0:
    safe_print("STDERR: " + result.stderr[-2000:])
    sys.exit(1)
safe_print("PACK SELESAI -> " + os.path.join(WORKDIR, "test_output.docx"))
