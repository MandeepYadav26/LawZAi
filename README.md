# LowZAI – AI-Powered Indian Legal Intelligence Platform

**LowZAI** is a Retrieval-Augmented Generation (RAG) legal information platform designed to help Indian citizens understand Indian laws, traffic regulations, penalties, legal rights, and legal procedures in plain language—supporting simple English as well as Hindi/Hinglish queries.

> **Disclaimer:** LowZAI provides general legal information grounded in official Indian legal sources for educational and informational purposes. It is **not** a substitute for professional legal advice or representation.

---

## Key Capabilities
- **Refined Hybrid RAG Engine (`ai_engine/`):**
  - **Hybrid Retrieval:** Combines L2-normalized stemmed TF-IDF / SentenceTransformer vector similarity (`0.42`) + normalized **BM25** (`0.30`) + field-weighted metadata overlap (`0.28`) + exact phrase bonus + **Act-qualified statutory boosts** (prevents cross-Act collisions such as `BNS Section 106` vs. `Transfer of Property Act Section 106`).
  - **Typo, Stemming & Hinglish Support:** Normalizes common spelling mistakes (`helmut`, `insurence`, `blak flim`, `divorse`, `cheq`), strips English/Hinglish stopwords, stems legal inflections (`driving`/`drive`, `penalties`/`penalty`), and expands colloquial Hindi/Hinglish and legacy IPC/CrPC/IEA codes (`498A`, `420`, `482`, `65B`, `304A`, `379`, etc.).
  - **Cross-Category Multi-Law Retrieval:** Automatically retrieves across intersecting modules (e.g., `"rash driving accident death"` surfaces both **BNS Sections 281 & 106(1)** and **MV Act Section 184**).
  - **Intent Detection & Confidence Calibration:** Detects user intent (`penalty`, `rights`, `procedure`, `exceptions`, `state_rules`, `comparison`, `definition`, `general`) to reorder deterministic answers and guide Gemini prompts, returning a calibrated `confidence` score (`0.25–0.98`).
  - **Dynamic Topic Suggestions & Anti-Hallucination:** Broad single-word or misspelled queries (`police`, `property`, `car`, `atm`, `arrested`, `divorsed`, `helmut`) return verified quick summaries plus clickable follow-up questions; out-of-scope, non-legal, and foreign-law queries are strictly declined.
  - **Comparison Engine & Multilingual Support:** Dual-retrieval Markdown side-by-side comparison tables (`FIR vs Zero FIR`, `CrPC 482 vs BNSS 482`, `ATM vs UPI`, plus universal pairs), **Hindi (Devanagari)** support, 3+ turn memory, official helplines (`14448`, `1930`, `1915`, `112`, `15100`, `181`, `1098`), and self-contained follow-ups (`0` broken out of `241` audited).
- **Verified Legal Dataset (`75` Records · `184` Chunks):**
  - **Module A — Traffic Law AI:** `20` records across all **14** motor vehicle categories (MV Act 1988/2019, CMVR 1989, Supreme Court rulings).
  - **Module B — Complete Indian Legal AI:** `55` records across all **20** Indian legal categories (BNS, BNSS, BSA, Constitution, CPA 2019, IT Act/DPDP, **8 Banking/RBI records** incl. ATM/UPI T+5/T+1 ₹100/day, Property, Family, Labour, Tax, RTI, etc.).
  - **Module C — Future Scope:** Voice assistant, full regional-language UI, legal document analyzer, case law search, and automated legal updates.
- **Two Frontend Editions:**
  - **React + Tailwind Dark Edition (`frontend/`):** Obsidian/midnight-blue fade theme with gold & rose-gold accents, foldable sidebar (`Ctrl+B`), snowfall canvas toggle, inline composer dropdowns, and structured citation cards.
  - **Lumeo HTML/CSS Edition (`LowZAI_Lumeo/`):** Standalone light-theme pure HTML5/CSS3/Vanilla JS interface served directly by FastAPI (zero Node/npm build required).

---

## Organized Folder Structure
```text
LowZAI/
├── frontend/               # React.js + Tailwind CSS dark AI workspace
│   └── src/
│       ├── components/     # Sidebar, SnowCap/effects, LegalAnswerCard, Footer
│       ├── pages/          # AI Chat (default), Traffic Law, Indian Law, Auth, About
│       └── services/       # Backend API client & auth session storage
├── backend/                # FastAPI REST API, JWT auth, SQLite/MySQL & RAG controller
│   ├── authentication/     # PBKDF2 password hashing & HS256 JWT tokens
│   ├── controllers/        # RAG orchestration, rate limiting, category filtering
│   ├── database/           # MySQL (production) & SQLite (local dev) connection manager
│   ├── models/             # Parameterized user & chat history repositories
│   ├── routes/             # /auth, /chat, /traffic, /laws endpoints
│   ├── schemas/            # Pydantic request/response contracts (incl. intent & confidence)
│   ├── config.py           # Environment configuration
│   └── main.py             # FastAPI app entrypoint & /health
├── ai_engine/              # Refined hybrid RAG, BM25, NLP & vector search engine
│   ├── classification/     # Module A/B, cross-module, state & vehicle type router
│   ├── document_loader/    # Structured JSON dataset & India Code PDF importer
│   ├── embeddings/         # SentenceTransformers + stemmed TF-IDF fallback
│   ├── prompts/            # Intent-aware, zero-hallucination prompt templates
│   ├── rag_pipeline/       # End-to-end RAG pipeline (Gemini API + deterministic fallback)
│   ├── retrieval/          # BM25 + vector + Act-qualified statute hybrid retriever
│   ├── text_processing/    # Cleaner, stemmer, typo fixer, Hinglish & statute extractor
│   └── vector_store/       # FAISS IndexFlatIP + pure-NumPy fallback
├── legal_dataset/          # 75 verified Indian legal JSON records + dataset_inventory.json
├── database/               # MySQL schema.sql & seed migrations
├── LowZAI_Lumeo/           # Standalone HTML/CSS/JS Lumeo edition (synced AI engine & data)
├── tests/                  # ai_tests, api_tests, and legal_accuracy_tests (28 tests)
├── documentation/          # SRS (REQUIREMENTS.md) & 16-week ROADMAP.md
├── requirements.txt        # Python backend & AI dependencies
├── .env.example            # Environment variable template
└── README.md
```

---

## Quick Start

### 1. Environment Configuration
Copy `.env.example` to `.env` and add your `GEMINI_API_KEY` and `JWT_SECRET_KEY` (optional for offline deterministic RAG mode; SQLite `database/lowzai_local.db` is used automatically when `USE_MYSQL=false`).

### 2. Run Root Project (React + FastAPI)
Start the backend API:
```powershell
python -m uvicorn backend.main:app --reload --port 8000
```
Start the React frontend in a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
- Frontend UI: `http://localhost:5173`
- API Docs: `http://localhost:8000/docs` | Health: `http://localhost:8000/health`

### 3. Run Standalone Lumeo HTML/CSS Edition
```powershell
cd LowZAI_Lumeo
python -m uvicorn backend.main:app --reload --port 8000
```
- UI + API (same origin): `http://localhost:8000`

### 4. Run Lint & Automated Tests
```powershell
python -m ruff check ai_engine backend tests
python -m pytest -v
```
Latest verified status: **28 passed** (`ruff`: all checks passed) in both the root project and `LowZAI_Lumeo/`, and **107/107 (100.0%) Recall@1**, **1.0000 MRR**, **26/26 non-grounded accuracy**, and **5.12 ms/query** on the 133-query benchmark (`43/43` unseen paraphrases, `0/241` broken suggestions).

### 5. MySQL Production Setup
Run [schema.sql](database/schema.sql) and [001_seed_reference_data.sql](database/migrations/001_seed_reference_data.sql) in MySQL 8.0+, then set `USE_MYSQL=true` and your `MYSQL_*` credentials in `.env`.

---

## Documentation
- [Project Requirements Specification (SRS)](documentation/REQUIREMENTS.md)
- [16-Week Development Roadmap](documentation/ROADMAP.md)
