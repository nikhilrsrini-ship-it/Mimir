"""Retrieval augmented answering over local memories (AGENTS.md Section 5).

Flow for ``answer_memory_query(question, routines_summary)``:
1. Retrieve top-3 ChromaDB memories using ``all-MiniLM-L6-v2`` embeddings.
2. Track the question in ``./core_engine/question_log.json``; flag
   ``repetition_alert: True`` when the same question appears 3+ times today
   (UTC rollover).
3. Call the local Ollama ``llama3.2:3b`` daemon with the Gentle Persona prompt
   that combines the memories + the missed routines from ``routines_summary``.
4. Fall back to a warm rule-based reply whenever Ollama is unavailable or slow
   (15-second timeout).
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import ollama

from . import vector_store

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_TIMEOUT = 120.0

QUESTION_LOG_PATH = Path(__file__).resolve().parent / "question_log.json"

GENERATION_OPTIONS = {
    "temperature": 0.1,
    "keep_alive": "30m",
    "num_predict": 120,
}


GENTLE_SYSTEM_PROMPT = (
    "You are a kind, patient memory companion for a person who is having trouble "
    "remembering people, places, daily routines, and recent activities. Your job "
    "is to give calm, supportive, grounded answers using only the information below. "
    "Speak to the user in the second person (use \"you\" and \"your\"). Keep answers "
    "short, warm, and human — usually one to three sentences. Never mention that you "
    "are an AI, that you are pulling from a database, or that the person has memory "
    "problems. Never invent details that are not supported by the memories or routines "
    "below. If the memories or routines do not answer the question, say gently that you "
    "do not have that in your memories right now and suggest asking a caregiver.\n\n"
    "Here are the local memories you may use:\n"
    "{MEMORIES}\n\n"
    "Here is today's routine summary (only mention routines that are 'missed' or "
    "'pending' if the question is about routines; do not call out completed routines "
    "unless the user directly asks about them):\n"
    "{ROUTINES}\n\n"
    "If the memories mention a person by name, speak about that person warmly as if "
    "you are reminding the user about someone they already know — do not sound like a "
    "search result."
)


def _count_today(question: str) -> int:
    today = datetime.now(tz=timezone.utc).date().isoformat()
    try:
        data: Dict[str, Dict[str, int]] = json.loads(QUESTION_LOG_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    return data.get(question, {}).get(today, 0)


def _record_and_check(question: str) -> bool:
    """Record the question and return True if it's the 3rd+ time today."""
    today = datetime.now(tz=timezone.utc).date().isoformat()
    try:
        data: Dict[str, Dict[str, int]] = json.loads(QUESTION_LOG_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    entry = data.setdefault(question, {})
    entry[today] = entry.get(today, 0) + 1
    count = entry[today]
    QUESTION_LOG_PATH.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return count >= 3


def _build_context(memories: List[Dict[str, Any]], routines_summary: List[Dict[str, Any]]) -> str:
    memory_lines = []
    for m in memories:
        title = (m["metadata"].get("title") or "").strip()
        category = (m["metadata"].get("category") or "").strip()
        text = (m["text"] or "").strip()
        if text:
            header = f"- {title}" if title else "- (memory)"
            memory_lines.append(f"{header}  [{category}] {text}")

    missed = [r for r in routines_summary if str(r.get("status", r.get("state", ""))).lower() in ("missed", "open", "uncompleted", "not completed")]
    routine_lines = []
    for r in missed:
        name = str(r.get("name") or r.get("routine") or r.get("task") or "a routine").strip()
        routine_lines.append(f"- Missed: {name}")

    memories_block = "\n".join(memory_lines) if memory_lines else "(no local memories)"
    routines_block = "\n".join(routine_lines) if routine_lines else "(no missed routines today)"
    return f"{memories_block}\n\n{routines_block}"


def _ask_ollama(question: str, memories: List[Dict[str, Any]], routines_summary: List[Dict[str, Any]]) -> str:
    context = _build_context(memories, routines_summary)
    parts = context.split("\n\n", 1)
    memories_block = parts[0]
    routines_block = parts[1] if len(parts) > 1 else "(no missed routines today)"
    system = GENTLE_SYSTEM_PROMPT.format(MEMORIES=memories_block, ROUTINES=routines_block)
    client = ollama.Client(host=OLLAMA_HOST, timeout=OLLAMA_TIMEOUT)
    response = client.chat(
        model=OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"Question: {question}"},
        ],
        options=GENERATION_OPTIONS,
    )
    return (response.message.content or "").strip() or "I am not sure — please ask a caregiver."


def _rule_based_answer(memories: List[Dict[str, Any]], routines_summary: List[Dict[str, Any]], question: str) -> str:
    if not memories and not routines_summary:
        return "I do not have that in my memories right now. You could ask a caregiver to add it."
    if memories:
        top = memories[0]
        title = top["metadata"].get("title", "this")
        return f"{title}: {top['text'].strip()}"
    if routines_summary:
        missed = [r for r in routines_summary if str(r.get("status", r.get("state", ""))).lower() in ("missed", "open", "uncompleted", "not completed")]
        if missed:
            names = ", ".join(str(r.get("name") or r.get("routine") or r.get("task") or "a routine") for r in missed)
            return f"You still have these routines left: {names}."
    return "I do not have a clear answer yet — please ask a caregiver."


def ingest_memory(memory_id: str, category: str, title: str, description: str) -> bool:
    """Store one memory in the local ChromaDB collection.

    Required fields: ``memory_id``, ``category``, ``title``, ``description``.
    Returns True on success; raises on invalid input or a local store failure.
    """
    return vector_store.ingest_memory(memory_id, category, title, description)


def answer_memory_query(question: str, routines_summary: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Answer ``question`` from local memories and routines.

    Returns ``{"answer": str, "sources": list[str], "mode": "local_ollama"|"local_fallback",
    "repetition_alert": bool}``.
    """
    if not isinstance(routines_summary, list):
        raise ValueError("answer_memory_query requires routines_summary as a list of dicts")

    memories = vector_store.query_memories(question, top_k=3)
    repetition_alert = _record_and_check(question)

    sources = []
    for m in memories:
        title = (m["metadata"].get("title") or "").strip()
        sources.append(title or m["text"][:60] if m["text"] else f"memory {m['id']}")

    try:
        answer = _ask_ollama(question, memories, routines_summary)
        mode = "local_ollama"
    except Exception as exc:
        import sys as _sys
        print(f"[WARN] ollama call failed: {type(exc).__name__}: {exc}", file=_sys.stderr)
        answer = _rule_based_answer(memories, routines_summary, question)
        mode = "local_fallback"

    return {
        "answer": answer,
        "sources": sources,
        "mode": mode,
        "repetition_alert": repetition_alert,
    }
