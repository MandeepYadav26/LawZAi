# LowZAI — Lumeo Edition (HTML + CSS + FastAPI)

A standalone, organized edition of **LowZAI** (AI-Powered Indian Legal Intelligence Platform) built with a **pure HTML5, CSS3, and Vanilla JavaScript** frontend modeled after the clean **Lumeo AI Assistant** light UI with smooth 60fps animations, served directly by **FastAPI**.

---

## Features
- **Lumeo-Style UI (`frontend/`):** Narrow icon rail with active lavender bar, floating 3D animated violet-magenta orb, dynamic greeting, elevated prompt card (`Attach`, `Response Style`, live purple **`Citation`** toggle, solid black Send button), 4 starter prompt cards, smooth slide-over History drawer, Search Thread modal (`Ctrl+K`), JWT Login/Signup modal, Traffic Law Explorer (14 categories), Indian Law Explorer (20 categories), Official Sources, and Dataset Inventory.
- **Zero Node/npm Build Required:** Served directly by FastAPI at `http://localhost:8000` (API + UI share the same origin).
- **Verified Legal Knowledge Base (`44` Records):** All 14 Module A traffic categories and all 20 Module B Indian law categories seeded with central provisions + official India Code PDF importer (`ai_engine/document_loader/ingest_india_code.py`).

---

## Folder Structure
```text
LowZAI_Lumeo/
├── frontend/
│   ├── index.html          # Pure HTML5 Lumeo workspace & modals
│   ├── css/
│   │   ├── styles.css      # Light theme, orb, cards, responsive layout
│   │   └── animations.css  # 60fps orb, entrance, drawer & toggle animations
│   └── js/
│       ├── api.js          # Fetch client & JWT session helpers
│       └── app.js          # Chat, citations, history, search & explorers
├── backend/                # FastAPI REST API + static frontend serving
├── ai_engine/              # RAG pipeline, Hinglish NLP, embeddings & PDF importer
├── legal_dataset/          # Categorized Indian legal JSON records (34 categories)
├── database/               # MySQL schema.sql & reference seed migrations
├── tests/                  # AI, API, and legal accuracy pytest suites
├── documentation/          # SRS & roadmap docs
├── requirements.txt
└── .env.example
```

---

## Quick Start
1. Optional: copy `.env.example` to `.env` and add your `GEMINI_API_KEY` and `JWT_SECRET_KEY`.
2. Start the server inside `LowZAI_Lumeo/`:
   ```powershell
   python -m uvicorn backend.main:app --reload --port 8000
   ```
3. Open **`http://localhost:8000`** in your browser.
   *(API Swagger Docs: `http://localhost:8000/docs` | Health: `http://localhost:8000/health`)*

## Run Checks
```powershell
python -m ruff check ai_engine backend tests
python -m pytest -v
```
