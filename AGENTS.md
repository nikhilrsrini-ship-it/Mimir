# AGENTS.md — Local-First AI Memory Companion (24-Hour Hackathon)

## 1. Project Overview & Privacy Mandate
- **Project Name:** SmritiCare (or team's chosen name)
- **Core Problem:** Individuals with memory difficulties struggle to recall familiar people, places, daily routines, and recent activities, while caregivers lack gentle, real-time visibility into missed daily tasks.
- **Privacy Guarantee (CRITICAL):** **100% Local-First & Offline-Capable.** Zero personal memories, photos, or routine logs are sent to cloud databases or external LLM APIs. All structured data lives in local SQLite (`./backend/data/companion.db`), all semantic memories live in local ChromaDB (`./core_engine/local_kb`), and all LLM inference runs locally via Ollama (`http://localhost:11434`).
- **Hackathon MVP Scope (Must-Haves for 3-Min Live Demo):**
  1. **Patient Companion View (`/`):** Large-font, high-contrast UI with Voice/Text Q&A, visual "My People & Places" photo cards, daily routine checklist (`"I Did This ✓"`), and a soft gentle reminder banner.
  2. **Caregiver Dashboard (`/caregiver`):** Missed-routine red alerts with `"Resolve"`, daily adherence progress bar, and a form to add new memories (people/places/notes) and daily routines.
  3. **Live Missed-Routine Loop:** Background scheduler + demo time-advance trigger showing a routine becoming overdue and firing both a gentle patient reminder and a caregiver alert.
- **Strict Non-Goals (DO NOT BUILD):** No user authentication/signup flows (single hardcoded patient profile), no cloud sync, no native mobile builds, no complex multi-tenant permissions.

---

## 2. Locked Tech Stack
- **Frontend:** React 18 + Vite + Tailwind CSS + Lucide Icons + Browser Web Speech API (`SpeechRecognition` & `speechSynthesis`)
- **Backend & Scheduler:** Python 3.11+ + FastAPI + Uvicorn + SQLite (`sqlite3` or `SQLAlchemy`) + `APScheduler`
- **Local AI & Vector Engine:** `chromadb` (persistent local client) + `sentence-transformers` (`all-MiniLM-L6-v2`) + `ollama` Python client (`llama3.2:3b` or `qwen2.5:3b`)
- **Run Mode:** Localhost (`Frontend: http://localhost:5173`, `Backend: http://localhost:8000`, `Ollama: http://localhost:11434`)

---

## 3. Monorepo Folder Structure & Team Ownership
**STRICT BOUNDARY RULE:** Only edit files inside your assigned folder unless explicitly instructed. Never refactor or rename files owned by another teammate.

```text
/
├── AGENTS.md                        # Shared source of truth (Teammate 4 updates on agreement)
├── seed.py                          # [OWNER: Teammate 4] Populates realistic persona data into SQLite + ChromaDB
├── frontend/                        # [OWNER: Teammate 1 - Frontend Lead | Branch: feat/frontend]
│   ├── src/
│   │   ├── pages/
│   │   │   ├── PatientCompanion.jsx # Route: / (Q&A, Voice Mic, Gentle Banner, Routines, People/Places)
│   │   │   └── CaregiverDash.jsx    # Route: /caregiver (Alerts, Adherence Bar, Add Memory/Routine Forms)
│   │   ├── components/
│   │   │   ├── Navbar.jsx           # View switcher + "100% Local & Private — Offline Mode" badge
│   │   │   ├── MemoryCard.jsx       # Visual photo card for People & Familiar Places
│   │   │   └── RoutineItem.jsx      # Large-button task row with "I Did This ✓"
│   │   ├── services/api.js          # Single API client with USE_MOCK toggle
│   │   └── mock/data.js             # Fallback mock data matching Section 6 JSON contracts
├── backend/                         # [OWNER: Teammate 2 - Backend Lead | Branch: feat/backend]
│   ├── main.py                      # FastAPI app, CORS("*"), APScheduler startup, router mounts
│   ├── database.py                  # SQLite connection & table initialization (./backend/data/companion.db)
│   ├── scheduler.py                 # Background job (every 60s) marking overdue routines as 'missed'
│   └── routes/
│       ├── memories.py              # GET/POST /api/memories
│       ├── routines.py              # GET/POST /api/routines, PATCH /api/routines/{id}/complete
│       ├── companion.py             # POST /api/ask
│       └── caregiver.py             # GET /api/caregiver/summary, PATCH /api/alerts/{id}/resolve, POST /api/demo/advance-time
└── core_engine/                     # [OWNER: Teammate 3 - AI & RAG Lead | Branch: feat/core-engine]
    ├── __init__.py                  # Exports ingest_memory() and answer_memory_query()
    ├── vector_store.py              # Persistent ChromaDB client (./core_engine/local_kb) + MiniLM embeddings
    └── rag_pipeline.py              # Context retrieval + Gentle Persona Ollama prompt + rule-based fallback
```
