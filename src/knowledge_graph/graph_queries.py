"""
Graph Queries - Chatbot Perda Kota Pekanbaru
============================================
Modul untuk mengeksekusi Cypher queries di Neo4j untuk Stage 1 Retrieval.
Mencari Perda yang relevan berdasarkan tema, topik, atau subtopik.
"""

import logging
from typing import List, Dict, Set
from src.knowledge_graph.neo4j_connection import Neo4jConnection
from src.knowledge_graph import local_graph

logger = logging.getLogger(__name__)

# Daftar kata tidak bermakna (stop words) untuk penyaringan kata kunci query
STOP_WORDS = {
    "apa", "bagaimana", "mengapa", "siapa", "kapan", "di mana", "dimana", "apakah",
    "tentang", "dan", "atau", "di", "ke", "dari", "pada", "dalam", "dengan", "atas",
    "untuk", "yang", "yg", "adalah", "merupakan", "perda", "peraturan", "daerah",
    "kota", "pekanbaru", "walikota", "perwa", "perwako", "nomor", "no", "tahun", "th",
    "tentang", "ttg", "bisa", "tolong", "jelaskan", "sebutkan", "tunjukkan", "ada",
    "adakah", "saja", "sanksinya", "sanksi", "denda", "aturan", "bagaimanakah"
}

def extract_keywords(query: str) -> List[str]:
    """Mengekstrak kata kunci penting dari query user."""
    # Bersihkan karakter non-alfanumerik
    clean_query = query.lower().replace(",", " ").replace(".", " ").replace("?", " ")
    words = clean_query.split()
    
    # Filter kata-kata penting
    keywords = [w for w in words if w not in STOP_WORDS and len(w) > 2]
    return keywords

def get_related_perda_by_keywords(query: str) -> List[str]:
    """
    Stage 1 Retrieval: Mencari daftar Perda ID yang relevan berdasarkan
    pencocokan kata kunci query terhadap Tema, Topik, atau Subtopik di Neo4j.
    """
    keywords = extract_keywords(query)
    if not keywords:
        logger.info("Tidak ada kata kunci khusus yang diekstrak dari query.")
        return []

    conn = Neo4jConnection()
    if not conn.check_connection():
        logger.info("Neo4j offline — memakai Local Graph (fallback) untuk Stage 1 Retrieval.")
        return local_graph.get_related_perda_by_keywords(query)

    perda_ids: Set[str] = set()
    
    # Query untuk mencocokkan kata kunci ke Tema, Topik, atau Subtopik dan mengambil Perda terkait
    cypher_query = """
    MATCH (p:Perda)
    WHERE any(kw IN $keywords WHERE 
        toLower(p.judul) CONTAINS kw OR
        exists {
            MATCH (p)-[:TERMASUK_TEMA]->(t:Tema)
            WHERE toLower(t.nama) CONTAINS kw
        } OR
        exists {
            MATCH (p)-[:TERMASUK_TOPIK]->(tp:Topik)
            WHERE toLower(tp.nama) CONTAINS kw
        } OR
        exists {
            MATCH (p)-[:TERMASUK_SUBTOPIK]->(st:Subtopik)
            WHERE toLower(st.nama) CONTAINS kw
        }
    )
    RETURN p.id AS perda_id
    """
    
    try:
        results = conn.query(cypher_query, {"keywords": keywords})
        for record in results:
            if record.get("perda_id"):
                perda_ids.add(record["perda_id"])
                
        # Ranking + batasi top-K agar filter tidak terlalu longgar (jaga Context Precision)
        ranked = local_graph.rank_and_limit(query, list(perda_ids))
        logger.info(
            f"Stage 1 Retrieval (Neo4j): {len(perda_ids)} kandidat -> {len(ranked)} Perda teratas "
            f"untuk kata kunci: {keywords}"
        )
        return ranked
    except Exception as e:
        logger.error(f"Error pada Stage 1 Retrieval (Neo4j): {e}. Fallback ke Local Graph.")
        return local_graph.get_related_perda_by_keywords(query)
    finally:
        conn.close()

def get_graph_context_for_prompt(perda_ids: List[str]) -> str:
    """
    Mengambil konteks relasi taksonomi (Tema -> Topik -> Subtopik)
    untuk Perda yang terpilih, guna memperkaya prompt LLM.
    """
    if not perda_ids:
        return "Tidak ada konteks kategori tematik khusus untuk pertanyaan ini."

    conn = Neo4jConnection()
    if not conn.check_connection():
        logger.info("Neo4j offline — memakai Local Graph (fallback) untuk konteks taksonomi.")
        return local_graph.get_graph_context_for_prompt(perda_ids)

    cypher_query = """
    MATCH (p:Perda)
    WHERE p.id IN $perda_ids
    OPTIONAL MATCH (p)-[:TERMASUK_TEMA]->(t:Tema)
    OPTIONAL MATCH (p)-[:TERMASUK_TOPIK]->(tp:Topik)
    OPTIONAL MATCH (p)-[:TERMASUK_SUBTOPIK]->(st:Subtopik)
    RETURN p.id AS id, p.judul AS judul, t.nama AS tema, tp.nama AS topik, collect(st.nama) AS subtopik
    """
    
    try:
        results = conn.query(cypher_query, {"perda_ids": perda_ids})
        context_lines = []
        for record in results:
            subs = ", ".join(record["subtopik"]) if record.get("subtopik") else "Umum"
            line = (
                f"- Perda ID: {record['id']}\n"
                f"  Judul: {record['judul']}\n"
                f"  Tema: {record.get('tema', 'Belum Diklasifikasi')}\n"
                f"  Topik: {record.get('topik', 'Belum Diklasifikasi')}\n"
                f"  Subtopik/Fokus: {subs}"
            )
            context_lines.append(line)
            
        return "\n\n".join(context_lines)
    except Exception as e:
        logger.error(f"Error saat membangun graf konteks (Neo4j): {e}. Fallback ke Local Graph.")
        return local_graph.get_graph_context_for_prompt(perda_ids)
    finally:
        conn.close()
