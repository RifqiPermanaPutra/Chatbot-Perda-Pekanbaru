"""
Neo4j Connection Manager - Chatbot Perda Kota Pekanbaru
======================================================
Modul untuk mengelola koneksi dan query ke Neo4j Database.
"""

import logging
from neo4j import GraphDatabase, Driver
from neo4j.exceptions import ServiceUnavailable

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

logger = logging.getLogger(__name__)

class Neo4jConnection:
    """
    Kelas singleton/helper untuk mengelola koneksi ke database Neo4j.
    """
    def __init__(self, uri: str = None, user: str = None, password: str = None):
        self.uri = uri or NEO4J_URI
        self.user = user or NEO4J_USER
        self.password = password or NEO4J_PASSWORD
        self._driver: Driver = None
        self.connect()

    def connect(self):
        """Membuka koneksi ke Neo4j."""
        try:
            self._driver = GraphDatabase.driver(
                self.uri, 
                auth=(self.user, self.password)
            )
            # Verifikasi koneksi
            self._driver.verify_connectivity()
            logger.info("✅ Berhasil terhubung ke Neo4j database")
        except ServiceUnavailable as e:
            logger.error(f"❌ Gagal terhubung ke Neo4j: {e}")
            logger.error("   Pastikan server Neo4j lokal Anda sedang berjalan.")
            self._driver = None
        except Exception as e:
            logger.error(f"❌ Error koneksi Neo4j: {e}")
            self._driver = None

    def close(self):
        """Menutup koneksi."""
        if self._driver:
            self._driver.close()
            logger.info("🔌 Koneksi Neo4j ditutup")

    @property
    def driver(self) -> Driver:
        """Mengembalikan driver Neo4j."""
        if not self._driver:
            self.connect()
        return self._driver

    def query(self, query: str, parameters: dict = None, db: str = None):
        """
        Menjalankan Cypher query dan mengembalikan hasil dalam bentuk list of dicts.
        """
        if not self.driver:
            logger.error("Driver Neo4j tidak tersedia. Query dilewati.")
            return []

        session = None
        try:
            session = self._driver.session(database=db) if db else self._driver.session()
            response = session.run(query, parameters or {})
            return [record.data() for record in response]
        except Exception as e:
            logger.error(f"❌ Error saat menjalankan Cypher query: {e}")
            logger.error(f"   Query: {query}")
            return []
        finally:
            if session:
                session.close()

    def check_connection(self) -> bool:
        """Memeriksa apakah koneksi aktif."""
        try:
            if self._driver:
                self._driver.verify_connectivity()
                return True
        except Exception:
            pass
        return False
