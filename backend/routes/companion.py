"""Mimir backend: POST /api/ask — gentle memory Q&A for the patient view.

The real answer comes from the local RAG pipeline in core_engine. Until that
module is merged, a read-only SQLite fallback answers from stored memories.
No cloud LLM calls are ever made here.
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, Field

from database import fetch_all

router = APIRouter(tags=["companion"])

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MOCK_FALLBACK = (
    "I'm not sure about that just yet, but you're safe and everything is all right. "
    "Would you like to look at your people and places?"
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


def _load_answer_memory_query():
    """Import hook for core_engine.rag_pipeline.answer_memory_query."""
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    try:
        from core_engine.rag_pipeline import answer_memory_query  # type: ignore

        return answer_memory_query
    except Exception:
        return None


# Resolved once at import; None means core_engine isn't available yet.
ANSWER_MEMORY_QUERY = _load_answer_memory_query()


def _mock_answer(question: str) -> str:
    """Temporary local answer built from stored memories (no LLM involved)."""
    lowered = question.lower()
    for memory in fetch_all("SELECT * FROM memories ORDER BY id DESC"):
        if memory["name"] and memory["name"].lower() in lowered:
            if memory["category"] == "person":
                detail = f", your {memory['relation']}" if memory["relation"] else ""
                extra = f" {memory['description']}" if memory["description"] else ""
                return f"That's {memory['name']}{detail}.{extra}"
            return f"{memory['name']}: {memory['description'] or 'a familiar place'}."
    return MOCK_FALLBACK


@router.post("/api/ask")
def ask(payload: AskRequest):
    """Answer a memory question using the local RAG pipeline, or the fallback."""
    question = payload.question.strip()

    if ANSWER_MEMORY_QUERY is None:
        return {"question": question, "answer": _mock_answer(question), "source": "mock"}

    try:
        result = ANSWER_MEMORY_QUERY(question)
    except TypeError:
        result = ANSWER_MEMORY_QUERY(question=question)  # keyword-only signature

    answer = result.get("answer", "") if isinstance(result, dict) else str(result)
    return {"question": question, "answer": answer, "source": "core_engine"}
