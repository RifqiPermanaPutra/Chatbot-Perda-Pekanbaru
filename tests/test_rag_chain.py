"""
Unit and Integration Tests - Chatbot Perda Pekanbaru
====================================================
Menguji kelancaran komponen RAG pipeline, fallback mechanism,
dan integritas data konfigurasi.
"""

import unittest
import sys
from pathlib import Path

# Tambahkan project root ke sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import CHUNK_SIZE, CHUNK_OVERLAP, LLM_PROVIDER
from src.rag.embeddings import get_embedding_function, MockEmbeddings
from src.rag.generator import get_llm, MockChatModel
from src.rag.retriever import retrieve_context
from src.rag.chain import run_rag_chain

class TestRAGPipeline(unittest.TestCase):
    
    def test_config_loading(self):
        """Memastikan konfigurasi global terbaca dengan baik."""
        self.assertGreater(CHUNK_SIZE, 0)
        self.assertGreaterEqual(CHUNK_OVERLAP, 0)
        self.assertIn(LLM_PROVIDER.lower(), ["gemini", "nvidia"])

    def test_embeddings_fallback(self):
        """Memastikan fungsi embedding dapat diinisialisasi (dengan fallback jika offline)."""
        embeddings = get_embedding_function()
        self.assertIsNotNone(embeddings)
        
        # Test mock embedding functions
        mock_emb = MockEmbeddings()
        docs = ["tes satu", "tes dua"]
        vecs = mock_emb.embed_documents(docs)
        self.assertEqual(len(vecs), 2)
        self.assertEqual(len(vecs[0]), 768)

    def test_llm_fallback(self):
        """Memastikan model LLM dapat dimuat (baik real API maupun Mock)."""
        llm = get_llm()
        self.assertIsNotNone(llm)
        
        # Jika tidak ada API key, harus menghasilkan MockChatModel
        if isinstance(llm, MockChatModel):
            self.assertIn(llm.provider_name, ["Google Gemini", "NVIDIA Nemotron"])

    def test_retriever_offline_resilience(self):
        """Memastikan retriever tetap berjalan meskipun Neo4j offline (fallback ke ChromaDB saja)."""
        embeddings = get_embedding_function()
        
        # Jalankan retrieval (gunakan mock/fallback)
        try:
            graph_context, retrieved_context, documents = retrieve_context(
                query="Berapa tarif sampah?",
                embeddings=embeddings,
                top_k=2,
                use_graph=True # Nyalakan graf untuk mengetes ketahanan koneksi
            )
            
            self.assertIsNotNone(graph_context)
            self.assertIsNotNone(retrieved_context)
            self.assertIsInstance(documents, list)
            print("  Resilience test passed: retriever handled offline databases successfully.")
        except Exception as e:
            self.fail(f"Retriever gagal dengan exception: {e}")

    def test_full_rag_chain(self):
        """Memastikan orkestrator chain mengembalikan struktur response yang benar."""
        try:
            result = run_rag_chain(query="Bagaimana aturan kawasan tanpa rokok?", use_graph=True)
            
            self.assertIn("query", result)
            self.assertIn("search_query", result)
            self.assertIn("answer", result)
            self.assertIn("graph_context", result)
            self.assertIn("retrieved_context", result)
            self.assertIn("source_documents", result)
            
            self.assertEqual(result["query"], "Bagaimana aturan kawasan tanpa rokok?")
            self.assertIsInstance(result["search_query"], str)
            self.assertIsInstance(result["answer"], str)
            self.assertGreater(len(result["answer"]), 0)
        except Exception as e:
            self.fail(f"RAG chain gagal dieksekusi: {e}")

if __name__ == "__main__":
    unittest.main()
