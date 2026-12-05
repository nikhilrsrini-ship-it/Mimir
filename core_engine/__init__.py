"""SmritiCare core engine — local-only retrieval augmented memory.

ChromaDB persists to ``./core_engine/local_kb``, embeddings come from the
locally cached ``all-MiniLM-L6-v2`` model, answers come from the local Ollama
``llama3.2:3b`` daemon, and repeated questions are tracked locally. Nothing
leaves the device.
"""

from .rag_pipeline import answer_memory_query, ingest_memory

__all__ = ["ingest_memory", "answer_memory_query"]
