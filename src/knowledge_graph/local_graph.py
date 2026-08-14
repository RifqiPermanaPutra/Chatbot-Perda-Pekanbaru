"""
Local Knowledge Graph (fallback tanpa Neo4j) - Chatbot Perda Kota Pekanbaru
==========================================================================
Menyediakan Stage-1 Retrieval (navigasi taksonomi Tema -> Topik -> Subtopik ->
Perda) TANPA memerlukan server Neo4j yang berjalan.

Graph dibangun in-memory dari data/metadata/taxonomy.json + perda_metadata.json,
memakai clean_perda_id yang sama dengan graph_builder sehingga perda_id yang
dikembalikan cocok dengan metadata di ChromaDB (format: PERDA-5-2021).

Modul ini menjadi cadangan otomatis di graph_queries saat Neo4j offline, sehingga
arsitektur Graph-Augmented RAG tetap berfungsi (mis. untuk demo & evaluasi RAGAS).
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Set

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import METADATA_DIR, GRAPH_STAGE1_TOP_K

logger = logging.getLogger(__name__)

# Bobot kecocokan kata kunci per bidang (field taksonomi lebih spesifik → bobot lebih tinggi)
_FIELD_WEIGHTS = {"subtopik": 2.0, "judul": 2.0, "topik": 1.5, "tema": 1.0}

# Kata tidak bermakna (stop words) untuk penyaringan kata kunci query.
STOP_WORDS = {
    "apa", "bagaimana", "mengapa", "siapa", "kapan", "di mana", "dimana", "apakah",
    "tentang", "dan", "atau", "di", "ke", "dari", "pada", "dalam", "dengan", "atas",
    "untuk", "yang", "yg", "adalah", "merupakan", "perda", "peraturan", "daerah",
    "kota", "pekanbaru", "walikota", "perwa", "perwako", "nomor", "no", "tahun", "th",
    "tentang", "ttg", "bisa", "tolong", "jelaskan", "sebutkan", "tunjukkan", "ada",
    "adakah", "saja", "sanksinya", "sanksi", "denda", "aturan", "bagaimanakah",
}


def extract_keywords(query: str) -> List[str]:
    """Mengekstrak kata kunci penting dari query user."""
    clean_query = query.lower().replace(",", " ").replace(".", " ").replace("?", " ")
    words = clean_query.split()
    return [w for w in words if w not in STOP_WORDS and len(w) > 2]


def clean_perda_id(jenis: str, nomor, tahun) -> str:
    """Normalisasi perda_id agar sesuai format ChromaDB (PERDA-5-2021)."""
    jenis_clean = "PERWA" if ("perwa" in str(jenis).lower() or "walikota" in str(jenis).lower()) else "PERDA"
    no_clean = re.sub(r"\.0$", "", str(nomor).strip())
    no_clean = no_clean.lstrip("0") or "0"  # '02' -> '2' agar cocok dgn perda_id ChromaDB
    tahun_clean = re.sub(r"\.0$", "", str(tahun).strip())
    m = re.search(r"(20\d{2})", tahun_clean)
    tahun_clean = m.group(1) if m else tahun_clean
    return f"{jenis_clean}-{no_clean}-{tahun_clean}"


# Cache index (dibangun sekali)
_INDEX: Dict[str, Dict] = None


def _build_index() -> Dict[str, Dict]:
    """Bangun index perda_id -> {judul, tema, topik, subtopik} dari metadata."""
    global _INDEX
    if _INDEX is not None:
        return _INDEX

    index: Dict[str, Dict] = {}
    metadata_path = METADATA_DIR / "perda_metadata.json"
    if not metadata_path.exists():
        logger.warning(f"perda_metadata.json tidak ditemukan di {metadata_path}. Local graph kosong.")
        _INDEX = index
        return _INDEX

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata_list = json.load(f)

    for p in metadata_list:
        try:
            pid = clean_perda_id(p.get("jenis", ""), p.get("nomor", ""), p.get("tahun", ""))
        except Exception:
            continue
        subtopik = p.get("subtopik", []) or []
        if isinstance(subtopik, str):
            subtopik = [subtopik]
        index[pid] = {
            "judul": p.get("judul", ""),
            "tema": p.get("tema", "") or "",
            "topik": p.get("topik", "") or "",
            "subtopik": subtopik,
        }

    logger.info(f"Local graph siap: {len(index)} Perda terindeks dari taksonomi.")
    _INDEX = index
    return _INDEX


def _score_perda(info: Dict, keywords: List[str]):
    """Hitung (jumlah kata kunci berbeda yang cocok, skor berbobot) untuk satu Perda."""
    fields = {
        "judul": (info.get("judul", "") or "").lower(),
        "tema": (info.get("tema", "") or "").lower(),
        "topik": (info.get("topik", "") or "").lower(),
        "subtopik": " ".join(info.get("subtopik", [])).lower(),
    }
    score = 0.0
    matched_kw = 0
    for kw in keywords:
        best = 0.0
        for field, text in fields.items():
            if kw in text:
                best = max(best, _FIELD_WEIGHTS[field])
        if best > 0:
            score += best
            matched_kw += 1
    return matched_kw, score


def _rank(candidates, keywords: List[str], top_k: int) -> List[str]:
    """Urutkan kandidat (list (pid, info)) berdasar spesifisitas lalu batasi top_k."""
    scored = []
    for pid, info in candidates:
        matched_kw, score = _score_perda(info, keywords)
        if matched_kw > 0:
            scored.append((pid, matched_kw, score))
    # Prioritas: jumlah kata kunci berbeda yang cocok (spesifik) -> skor berbobot
    scored.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return [pid for pid, _, _ in scored[:top_k]]


def rank_and_limit(query: str, perda_ids: List[str], top_k: int = None) -> List[str]:
    """
    Ranking + batasi daftar perda_id (dipakai juga oleh jalur Neo4j) agar Stage-1
    tidak mengembalikan terlalu banyak Perda untuk kata kunci umum.
    """
    top_k = top_k or GRAPH_STAGE1_TOP_K
    keywords = extract_keywords(query)
    if not keywords or not perda_ids:
        return perda_ids[:top_k]
    index = _build_index()
    # Pertahankan id yang tak ada di index (mis. hanya ada di Neo4j) dengan skor minimal
    candidates = [(pid, index.get(pid, {})) for pid in perda_ids]
    ranked = _rank(candidates, keywords, top_k)
    # Jika ranking mengosongkan semua (tak ada info), kembalikan potongan awal
    return ranked if ranked else perda_ids[:top_k]


def get_related_perda_by_keywords(query: str, top_k: int = None) -> List[str]:
    """
    Stage 1 (lokal): cari perda_id relevan dengan mencocokkan kata kunci query
    terhadap judul/tema/topik/subtopik, lalu RANKING & batasi ke top_k Perda
    paling spesifik. Mengembalikan list perda_id (format cocok ChromaDB).
    """
    top_k = top_k or GRAPH_STAGE1_TOP_K
    keywords = extract_keywords(query)
    if not keywords:
        return []

    index = _build_index()
    ranked = _rank(list(index.items()), keywords, top_k)
    logger.info(
        f"Local graph (Stage 1): {len(ranked)} Perda teratas (top-{top_k}) untuk kata kunci: {keywords}"
    )
    return ranked


def get_graph_context_for_prompt(perda_ids: List[str]) -> str:
    """Konteks taksonomi (Tema -> Topik -> Subtopik) untuk perda terpilih."""
    if not perda_ids:
        return "Tidak ada konteks kategori tematik khusus untuk pertanyaan ini."

    index = _build_index()
    lines = []
    for pid in perda_ids:
        info = index.get(pid)
        if not info:
            continue
        subs = ", ".join(info.get("subtopik", [])) if info.get("subtopik") else "Umum"
        lines.append(
            f"- Perda ID: {pid}\n"
            f"  Judul: {info.get('judul', '-')}\n"
            f"  Tema: {info.get('tema') or 'Belum Diklasifikasi'}\n"
            f"  Topik: {info.get('topik') or 'Belum Diklasifikasi'}\n"
            f"  Subtopik/Fokus: {subs}"
        )

    return "\n\n".join(lines) if lines else "Tidak ada konteks kategori tematik khusus untuk pertanyaan ini."
