# LowZAI — Lumeo Edition (HTML + CSS + FastAPI)

A standalone, organized edition of **LowZAI** (AI-Powered Indian Legal Intelligence Platform) built with a **pure HTML5, CSS3, and Vanilla JavaScript** frontend modeled after the clean **Lumeo AI Assistant** light UI with smooth 60fps animations, served directly by **FastAPI**.

> **Disclaimer:** LowZAI provides general legal information grounded in official Indian legal sources for educational and informational purposes. It is **not** a substitute for professional legal advice or representation.

---

## Features
- **Lumeo-Style UI (`frontend/`):** Narrow icon rail with active lavender bar, floating 3D animated violet-magenta orb, dynamic greeting, elevated prompt card (`Attach`, `Response Style`, live purple **`Citation`** toggle, solid black Send button), 4 starter prompt cards, smooth slide-over History drawer, Search Thread modal (`Ctrl+K`), JWT Login/Signup modal, Traffic Law Explorer (14 categories), Indian Law Explorer (20 categories), Official Sources, and Dataset Inventory.
- **Refined Hybrid RAG Engine (`ai_engine/`):**
  - Hybrid **BM25 + vector similarity + field-weighted overlap + Act-qualified statute boost** (prevents cross-Act collisions like `BNS 106` vs. `TPA 106`).
  - Automatic typo tolerance (`helmut`, `insurence`, `blak flim`, `divorse`, `cheq`), legal stemming, English/Hinglish stopword filtering, and legacy IPC/CrPC/IEA mapping.
  - Cross-category multi-law retrieval (e.g., `"rash driving accident death"` surfaces both **BNS 281/106(1)** and **MV Act 184**).
  - Intent detection (`penalty`, `rights`, `procedure`, `exceptions`, `state_rules`, `comparison`, `definition`, `general`), side-by-side **Markdown comparison tables**, **Hindi (Devanagari)** support, 3+ turn memory, calibrated `confidence` score (`0.25–0.98`), verified official helplines (`14448`, `1930`, `1915`, `112`, `15100`, `181`, `1098`), self-contained follow-ups, word-catch quick summaries, foreign/non-legal guards, and strict anti-hallucination fallback.
- **Zero Node/npm Build Required:** Served directly by FastAPI at `http://localhost:8000` (API + UI share the same origin).
- **Verified Legal Knowledge Base (`75` Records · `184` Chunks):** `20` Traffic Law records across all **14** Module A categories and `55` Indian Law records across all **20** Module B categories (including **8 Banking/RBI records**), plus official India Code PDF importer (`ai_engine/document_loader/ingest_india_code.py`).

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
├── ai_engine/              # Refined BM25+vector RAG, typo/stem NLP, intent & PDF importer
├── legal_dataset/          # 75 verified Indian legal JSON records (34 categories)
├── database/               # MySQL schema.sql & reference seed migrations
├── tests/                  # AI, API, and legal accuracy pytest suites (28 tests)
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
Latest verified status: **28 passed** (`ruff`: all checks passed) · **107/107 (100.0%) Recall@1** · **1.0000 MRR** · **5.12 ms/query**.
