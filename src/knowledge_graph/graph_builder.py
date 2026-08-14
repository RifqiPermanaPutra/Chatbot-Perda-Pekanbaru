"""
Knowledge Graph Builder - Chatbot Perda Kota Pekanbaru
======================================================
Modul untuk membangun Neo4j Knowledge Graph dari data taxonomy dan metadata Perda.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from src.knowledge_graph.neo4j_connection import Neo4jConnection
from config import METADATA_DIR

import re

logger = logging.getLogger(__name__)

def clean_perda_id(jenis: str, nomor: str, tahun: str) -> str:
    """Mendeduksi dan menormalisasi perda_id agar sesuai dengan format di ChromaDB."""
    jenis_clean = "PERWA" if "perwa" in jenis.lower() or "walikota" in jenis.lower() else "PERDA"
    no_clean = re.sub(r'\.0$', '', str(nomor).strip())
    tahun_clean = re.sub(r'\.0$', '', str(tahun).strip())
    tahun_match = re.search(r'(20\d{2})', tahun_clean)
    tahun_clean = tahun_match.group(1) if tahun_match else tahun_clean
    return f"{jenis_clean}-{no_clean}-{tahun_clean}"

def setup_constraints(conn: Neo4jConnection):
    """Membuat unique constraints di Neo4j untuk mencegah duplikasi."""
    logger.info("Membuat unique constraints di Neo4j...")
    
    # Neo4j 5.x syntax
    constraints = [
        "CREATE CONSTRAINT tema_nama IF NOT EXISTS FOR (t:Tema) REQUIRE t.nama IS UNIQUE",
        "CREATE CONSTRAINT topik_nama IF NOT EXISTS FOR (tp:Topik) REQUIRE tp.nama IS UNIQUE",
        "CREATE CONSTRAINT subtopik_nama IF NOT EXISTS FOR (st:Subtopik) REQUIRE st.nama IS UNIQUE",
        "CREATE CONSTRAINT perda_id IF NOT EXISTS FOR (p:Perda) REQUIRE p.id IS UNIQUE"
    ]
    
    for cypher in constraints:
        conn.query(cypher)
    logger.info("Constraints berhasil dikonfigurasi.")

def clear_database(conn: Neo4jConnection):
    """Menghapus semua node dan hubungan di database."""
    logger.info("🧹 Membersihkan database Neo4j (menghapus semua node & hubungan)...")
    conn.query("MATCH (n) DETACH DELETE n")
    logger.info("Database bersih.")

def build_taxonomy_nodes(conn: Neo4jConnection, taxonomy_data: Dict) -> int:
    """Membangun node Tema, Topik, Subtopik dan hubungannya."""
    logger.info("Membangun nodes dari taxonomy...")
    count = 0
    
    for tema_entry in taxonomy_data.get("taxonomy", []):
        tema_name = tema_entry["tema"]
        tema_desc = tema_entry.get("deskripsi", "")
        
        # 1. Buat Tema
        conn.query(
            "MERGE (t:Tema {nama: $nama}) SET t.deskripsi = $desc",
            {"nama": tema_name, "desc": tema_desc}
        )
        count += 1
        
        for topik_entry in tema_entry.get("topik", []):
            topik_name = topik_entry["nama"]
            
            # 2. Buat Topik & hubungkan ke Tema
            conn.query(
                """
                MERGE (tp:Topik {nama: $topik_name})
                WITH tp
                MATCH (t:Tema {nama: $tema_name})
                MERGE (t)-[:MEMILIKI_TOPIK]->(tp)
                """,
                {"topik_name": topik_name, "tema_name": tema_name}
            )
            count += 1
            
            for st_name in topik_entry.get("subtopik", []):
                # 3. Buat Subtopik & hubungkan ke Topik
                conn.query(
                    """
                    MERGE (st:Subtopik {nama: $st_name})
                    WITH st
                    MATCH (tp:Topik {nama: $topik_name})
                    MERGE (tp)-[:MEMILIKI_SUBTOPIK]->(st)
                    """,
                    {"st_name": st_name, "topik_name": topik_name}
                )
                count += 1
                
    logger.info(f"Berhasil membangun {count} nodes dari taxonomy.")
    return count

def build_perda_nodes(conn: Neo4jConnection, metadata_list: List[Dict]) -> int:
    """Membangun node Perda dan menghubungkannya dengan Tema, Topik, dan Subtopik."""
    logger.info("Membangun nodes Perda dan hubungannya...")
    count = 0
    
    for perda in metadata_list:
        nomor = perda["nomor"]
        tahun = perda["tahun"]
        jenis = perda["jenis"]
        perda_id = clean_perda_id(jenis, nomor, tahun)
        judul = perda["judul"]
        file_pdf = perda["file_pdf"]
        tanggal_penetapan = perda.get("tanggal_penetapan", "")
        status = perda.get("status", "Berlaku")
        
        # 1. Buat node Perda
        conn.query(
            """
            MERGE (p:Perda {id: $perda_id})
            SET p.judul = $judul,
                p.nomor = $nomor,
                p.tahun = $tahun,
                p.jenis = $jenis,
                p.file_pdf = $file_pdf,
                p.tanggal_penetapan = $tanggal_penetapan,
                p.status = $status
            """,
            {
                "perda_id": perda_id,
                "judul": judul,
                "nomor": nomor,
                "tahun": tahun,
                "jenis": jenis,
                "file_pdf": file_pdf,
                "tanggal_penetapan": tanggal_penetapan,
                "status": status
            }
        )
        count += 1
        
        # 2. Hubungkan ke Tema
        tema_name = perda.get("tema")
        if tema_name:
            conn.query(
                """
                MATCH (p:Perda {id: $perda_id})
                MATCH (t:Tema {nama: $tema_name})
                MERGE (p)-[:TERMASUK_TEMA]->(t)
                """,
                {"perda_id": perda_id, "tema_name": tema_name}
            )
            
        # 3. Hubungkan ke Topik
        topik_name = perda.get("topik")
        if topik_name:
            conn.query(
                """
                MATCH (p:Perda {id: $perda_id})
                MATCH (tp:Topik {nama: $topik_name})
                MERGE (p)-[:TERMASUK_TOPIK]->(tp)
                """,
                {"perda_id": perda_id, "topik_name": topik_name}
            )
            
        # 4. Hubungkan ke Subtopik
        for st_name in perda.get("subtopik", []):
            conn.query(
                """
                MATCH (p:Perda {id: $perda_id})
                MATCH (st:Subtopik {nama: $st_name})
                MERGE (p)-[:TERMASUK_SUBTOPIK]->(st)
                """,
                {"perda_id": perda_id, "st_name": st_name}
            )
            
    logger.info(f"Berhasil membangun {count} nodes Perda dan relasinya.")
    return count

def build_knowledge_graph(clear_first: bool = True):
    """Fungsi utama untuk membangun Knowledge Graph di Neo4j."""
    conn = Neo4jConnection()
    
    if not conn.check_connection():
        logger.error("❌ Gagal membangun Knowledge Graph: Neo4j tidak terjangkau.")
        return False
        
    try:
        # Load files
        taxonomy_path = METADATA_DIR / "taxonomy.json"
        metadata_path = METADATA_DIR / "perda_metadata.json"
        
        if not taxonomy_path.exists() or not metadata_path.exists():
            logger.error(f"❌ File metadata tidak lengkap di {METADATA_DIR}")
            return False
            
        with open(taxonomy_path, 'r', encoding='utf-8') as f:
            taxonomy_data = json.load(f)
            
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata_list = json.load(f)
            
        if clear_first:
            clear_database(conn)
            
        setup_constraints(conn)
        
        build_taxonomy_nodes(conn, taxonomy_data)
        build_perda_nodes(conn, metadata_list)
        
        logger.info("🎉 Pembangunan Knowledge Graph berhasil!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Gagal membangun Knowledge Graph: {e}")
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    print("=" * 60)
    print("Membangun Neo4j Knowledge Graph...")
    print("=" * 60)
    build_knowledge_graph(clear_first=True)
