"""Persistent local vector store: ChromaDB + locally loaded all-MiniLM-L6-v2.

Design notes
------------
* Storage lives under ``./core_engine/local_kb`` (git-ignored).
* A single ``memories`` collection holds all upserted memories keyed by their
  ``memory_id``.
* Embeddings are computed locally by ``sentence-transformers``; ``local_files_only=True``
  keeps the load offline — the model must already be cached.
* ChromaDB anonymized telemetry is disabled. Nothing is fetched or reported
  under the hood.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
COLLECTION_NAME = "memories"
KB_PATH = Path(__file__).resolve().parent / "local_kb"


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    # local_files_only keeps the load offline: the model must already be cached.
    return SentenceTransformer(MODEL_NAME, local_files_only=True)


class MiniLMEmbeddingFunction(EmbeddingFunction[Documents]):
    """ChromaDB embedding function backed by the local MiniLM model."""

    def __call__(self, input: Documents) -> Embeddings:
        return _model().encode(list(input), normalize_embeddings=True).tolist()

    @staticmethod
    def name() -> str:
        return "smriticare-local-minilm"

    def get_config(self) -> Dict[str, Any]:
        return {"model_name": MODEL_NAME}

    @staticmethod
    def build_from_config(config: Dict[str, Any]) -> "MiniLMEmbeddingFunction":
        return MiniLMEmbeddingFunction()


@lru_cache(maxsize=1)
def _collection() -> Collection:
    KB_PATH.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(
        path=str(KB_PATH),
        settings=Settings(anonymized_telemetry=False),
    )
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=MiniLMEmbeddingFunction(),
        metadata={"hnsw:space": "cosine"},
    )


def ingest_memory(memory_id: str, category: str, title: str, description: str) -> bool:
    """Upsert one memory into the local collection.

    Returns True on success. Raises on a non-empty failure (id collision, model
    offline, chromadb issue, etc.).
    """
    if not memory_id or not memory_id.strip():
        raise ValueError("ingest_memory requires a non-empty memory_id")

    text = (description or "").strip()
    if not text and (title or "").strip():
        title = title.strip()
        text = title if category.lower() not in {"person", "place"} else f"{title}"
    if not text:
        raise ValueError("ingest_memory requires at least non-empty description or title")

    _collection().upsert(
        ids=[memory_id],
        documents=[text],
        metadatas=[{"memory_id": memory_id, "category": category, "title": title}],
        )
    return True


def query_memories(text: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Return the top_k most similar memories as {id, text, metadata}."""
    collection = _collection()
    n_results = min(top_k, collection.count())
    if n_results < 1:
        return []

    result = collection.query(query_texts=[text], n_results=n_results, include=["documents", "metadatas"])
    ids = result["ids"][0]
    documents = result["documents"][0] or []
    metadatas = result["metadatas"][0] if result["metadatas"] is not None else []
    return [
        {
            "id": mem_id,
            "text": document,
            "metadata": metadata or {},
        }
        for mem_id, document, metadata in zip(ids, documents, metadatas)
    ]
