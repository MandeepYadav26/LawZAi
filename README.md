# LowZAI – AI-Powered Indian Legal Intelligence Platform

**LowZAI** is a Retrieval-Augmented Generation (RAG) legal information platform designed to help Indian citizens understand Indian laws, traffic regulations, penalties, legal rights, and legal procedures in plain language—supporting simple English as well as Hindi and Hinglish queries.

> **Disclaimer:** LowZAI provides general legal information grounded in official Indian legal sources for educational and informational purposes. It is **not** a substitute for professional legal advice or representation.

---

## Project Modules
- **Module A — Traffic Law AI:** 14 core traffic and motor vehicle categories (Motor Vehicles Act, 1988, CMVR, 1989, state rules, and court judgments).
- **Module B — Complete Indian Legal AI:** 20 Indian legal categories prioritizing central legislation first, with progressive state-level expansion.
- **Module C — Future Scope:** Voice assistant, full regional-language UI, legal document analyzer, case law search, and automated legal updates.

---

## Organized Folder Structure
```text
LowZAI/
├── frontend/               # React.js + Tailwind CSS web application (6 pages)
│   └── src/
│       ├── components/     # Navbar, Footer, LegalAnswerCard
│       ├── pages/          # Home, AI Chat, Traffic Law, Indian Law, Auth, About
│       └── services/       # Backend API client & auth session storage
├── backend/                # FastAPI REST API, JWT auth, SQLite/MySQL & RAG controller
│   ├── authentication/     # PBKDF2 password hashing & HS256 JWT tokens
│   ├── controllers/        # RAG orchestration, rate limiting, category filtering
│   ├── database/           # MySQL (production) & SQLite (local dev) connection manager
│   ├── models/             # Parameterized user & chat history repositories
│   ├── routes/             # /auth, /chat, /traffic, /laws endpoints
│   ├── schemas/            # Pydantic request/response contracts
│   ├── config.py           # Environment configuration
│   └── main.py             # FastAPI app entrypoint & /health
├── ai_engine/              # Document loading, Hinglish NLP, embeddings, FAISS/NumPy RAG
│   ├── classification/     # Module A/B, state jurisdiction & vehicle type router
│   ├── document_loader/    # Structured JSON dataset & PyMuPDF/PyPDF2 PDF loaders
│   ├── embeddings/         # SentenceTransformers + offline TF-IDF fallback
│   ├── prompts/            # Grounded zero-hallucination prompt templates
│   ├── rag_pipeline/       # End-to-end RAG pipeline (Gemini API + deterministic fallback)
│   ├── retrieval/          # Hybrid semantic + keyword/phrase retriever
│   ├── text_processing/    # Cleaner, section regex parser, Hinglish normalizer, chunker
│   └── vector_store/       # FAISS IndexFlatIP + pure-NumPy fallback
├── legal_dataset/          # Categorized Indian legal JSON records + dataset_inventory.json
├── database/               # MySQL schema.sql & seed migrations
├── tests/                  # Organized ai_tests, api_tests, and legal_accuracy_tests
├── documentation/          # SRS (REQUIREMENTS.md) & 16-week ROADMAP.md
├── requirements.txt        # Python backend & AI dependencies
├── .env.example            # Environment variable template
└── README.md
```

---

## Quick Start

### 1. Environment Configuration
Copy `.env.example` to `.env` and add your `GEMINI_API_KEY` and `JWT_SECRET_KEY` (optional for local offline deterministic RAG testing; SQLite `database/lowzai_local.db` is used automatically when `USE_MYSQL=false`).

### 2. Run Backend API
```powershell
python -m uvicorn backend.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs` and health status at `http://localhost:8000/health`.

### 3. Run Frontend Web App
```powershell
cd frontend
npm install
npm run dev
```

### 4. Run Automated Tests
```powershell
python -m pytest -v
```

### 5. MySQL Production Setup
Run [schema.sql](database/schema.sql) and [001_seed_reference_data.sql](database/migrations/001_seed_reference_data.sql) in MySQL 8.0+, then set `USE_MYSQL=true` and your `MYSQL_*` credentials in `.env`.

---

## Documentation
- [Project Requirements Specification (SRS)](documentation/REQUIREMENTS.md)
- [16-Week Development Roadmap](documentation/ROADMAP.md)
