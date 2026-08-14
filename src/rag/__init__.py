"""
RAG Pipeline Module
===================
Core Retrieval-Augmented Generation pipeline:
- embeddings: NVIDIA NV-Embed wrapper
- vector_store: ChromaDB operations
- retriever: Two-Stage Retriever (Neo4j → ChromaDB)
- generator: NVIDIA Nemotron-3 generation
- chain: RAG chain orchestrator
"""
