# LowZAI — AI-Powered Indian Legal Intelligence Platform
**Final Project Report & Presentation Guide**

| Field | Details |
| :--- | :--- |
| **Project Title** | LowZAI — AI-Powered Indian Legal Intelligence Platform |
| **Domain** | Artificial Intelligence, Machine Learning, NLP, Legal Technology (LegalTech) |
| **Approach** | Retrieval-Augmented Generation (RAG) + Full-Stack Web Development |
| **Target Jurisdiction** | India (Central Acts, CMVR, RBI Circulars, Supreme Court Rulings; expandable to States) |
| **Report Date** | December 29, 2026 |
| **Dataset Version** | `v3.1.0` (`75` verified records · `184` indexed chunks · `34` legal categories) |
| **Automated Quality Status** | `28 / 28` pytest tests passing · `0` Ruff lint errors · `100.0%` Recall@1 (`133`-query benchmark) |

> **Important Disclaimer:** LowZAI provides general legal information grounded in public Indian statutes, official government circulars, and landmark court judgments for educational and informational purposes. It is **not** a substitute for professional legal advice or representation.

---

## 1. Abstract & Executive Summary

Most Indian citizens struggle to navigate complex statutory language across traffic regulations, criminal laws (including the July 2024 transition from IPC/CrPC/IEA to BNS/BNSS/BSA), consumer rights, banking protections, and civil procedures. Standard general-purpose AI chatbots often **hallucinate** outdated section numbers, incorrect penalty amounts, or foreign laws when answering Indian legal questions.

**LowZAI** solves this problem by combining a **grounded Retrieval-Augmented Generation (RAG)** engine with **two modern web interfaces** and a **verified structured legal knowledge base**. Users can ask questions in plain **English**, **Hinglish** (e.g., *"bina helmet bike chalane pe kitna challan hai?"*), or **Hindi (Devanagari)** (e.g., *"हेलमेट चालान"*), including typos and broad single-word queries, and receive structured answers citing exact Acts, Sections, penalties, exceptions, Supreme Court rulings, official government portals, and public helplines.

---

## 2. Problem Statement & Objectives

### Problem Statement
1. Legal terminology creates a barrier for ordinary citizens seeking basic rights and penalty information.
2. Recent statutory reforms (**BNS, BNSS, and BSA 2023**, effective **1 July 2024**) confuse users searching by legacy IPC/CrPC/IEA numbers.
3. Generic LLMs can fabricate legal sections or cite foreign jurisdictions (e.g., US/UK laws) for Indian questions.

### Project Objectives
- Build a natural-language legal assistant requiring **no prior knowledge of legal terminology**.
- Cover **Module A (Traffic Law AI — 14 categories)** and **Module B (Complete Indian Legal AI — 20 categories)**.
- Enforce **strict source grounding** with zero fabricated sections, penalties, or judgments.
- Support **English, Hinglish, and Hindi (Devanagari)** plus common spelling mistakes and multi-turn follow-ups.
- Deliver **side-by-side comparison tables** for difference queries (e.g., *FIR vs Zero FIR*, *ATM vs UPI failed transaction*, *CrPC 482 vs BNSS 482*).
- Provide verified official sources, `last_verified` dates, jurisdiction labels, and Indian emergency/redressal helplines.

---

## 3. System Architecture

LowZAI follows a clean **5-layer modular architecture** separating UI, REST APIs, AI/RAG intelligence, curated legal knowledge, and database persistence.

```mermaid
flowchart TD
    U["Citizen (English / Hinglish / Hindi)"] --> FE["Frontend Layer<br/>React + Tailwind Dark UI (frontend/)<br/>OR Lumeo HTML/CSS/JS UI (LowZAI_Lumeo/)"]
    FE -->|REST JSON + JWT| BE["Backend Layer (FastAPI)<br/>Auth · Rate Limiting · Controllers · Routers"]
    BE --> AI["AI Intelligence Layer (ai_engine/)<br/>Typo Fix · Hinglish/Hindi NLP · Classifier<br/>BM25 + Vector + RRF Hybrid Retriever<br/>Comparison & Multi-Turn Engine"]
    AI --> KL["Legal Knowledge Layer (legal_dataset/)<br/>75 Verified Records · 184 Chunks<br/>14 Traffic + 20 Indian Law Categories"]
    BE --> DB["Database Layer<br/>MySQL 8.0 (Schema: 11 Tables) / SQLite (Local Dev)<br/>Users · Chat History · Legal Metadata"]
    AI --> LLM["Response Synthesis<br/>Gemini API (Grounded Prompt)<br/>+ Deterministic Grounded Fallback"]
    LLM --> BE
```

### Layer Responsibilities
1. **Frontend Layer:** Two synchronized UIs:
   - **React + Tailwind Dark Edition (`frontend/`):** Obsidian-to-midnight-blue fade theme with gold & rose-gold accents, foldable sidebar (`Ctrl+B`), snowfall toggle, structured citation cards, and styled Markdown comparison tables.
   - **Lumeo HTML/CSS/JS Edition (`LowZAI_Lumeo/`):** Zero-build light-theme interface served directly by FastAPI with an animated violet-magenta orb, slide-over history drawer, `Ctrl+K` thread search, and category explorers.
2. **Backend Layer (`backend/`):** Layered FastAPI app with PBKDF2 password hashing, HS256 JWT authentication, sliding-window rate limiting, typed Pydantic v2 schemas, and clean route separation (`/auth`, `/chat`, `/traffic`, `/laws`, `/health`).
3. **AI Intelligence Layer (`ai_engine/`):** Pure-Python/NumPy-capable RAG pipeline with optional `sentence-transformers` and `FAISS` upgrades, pre-compiled regex processing, hybrid BM25 + vector + RRF ranking, Act-qualified statute disambiguation, comparison engine, and Gemini/deterministic synthesis.
4. **Legal Knowledge Layer (`legal_dataset/`):** Structured, metadata-validated JSON files (`act`, `section`, `category`, `jurisdiction`, `source`, `source_url`, `last_verified`, `penalties`, `exceptions`, `judgments`, `keywords`) plus an official PDF ingestion CLI (`ai_engine/document_loader/ingest_india_code.py`).
5. **Database Layer (`database/`):** Production MySQL 8.0 schema (`database/schema.sql` with 11 relational tables + seed migration `001_seed_reference_data.sql`) and automatic zero-config SQLite fallback (`database/lowzai_local.db`) for local development.

---

## 4. End-to-End RAG & Query Pipeline

```mermaid
flowchart LR
    Q["User Query"] --> C1{"Greeting / Meta?"}
    C1 -->|Yes| G1["Friendly LowZAI Reply<br/>+ Starter Chips"]
    C1 -->|No| C2{"Non-Legal Trap?"}
    C2 -->|Yes| G2["Polite Non-Legal<br/>Refusal"]
    C2 -->|No| C3{"Foreign Law<br/>(UK/US/etc.)?"}
    C3 -->|Yes| G3["Jurisdiction Notice<br/>(Indian Law Only)"]
    C3 -->|No| C4{"Comparison<br/>(X vs Y)?"}
    C4 -->|Yes| CMP["Dual Retrieval +<br/>Side-by-Side Table"]
    C4 -->|No| MT["Multi-Turn Anchor<br/>+ Typo/Hindi/Hinglish<br/>Expansion"]
    MT --> CLS["Classifier + Intent<br/>(Penalty/Rights/etc.)"]
    CLS --> RET["Hybrid Retriever<br/>Vector + BM25 + RRF<br/>+ Statute Boost"]
    RET -->|Hit Found| SYN["Gemini / Deterministic<br/>Grounded Synthesis<br/>+ Helplines + Citations"]
    RET -->|No Hit| WC{"Broad Word Match?"}
    WC -->|Yes| TS["Caught-Word Quick Info<br/>+ Clickable Questions"]
    WC -->|No| FB["Uncertainty Fallback<br/>(No Fabrication)"]
```

### Key AI Engineering Highlights
- **Typo, Stemming & Multilingual Normalization (`processor.py`):** Fixes spelling errors (`helmut`, `insurence`, `blak flim`, `divorse`, `cheq`, `diffrence`, `eitizen`), applies lightweight legal stemming (`driving`=`drive`, `penalties`=`penalty`) while protecting section codes (`194d`, `66c`, `234f`), and expands **Hinglish**, **Devanagari Hindi**, and **legacy IPC/CrPC/IEA** terms using longest-match-first non-overlapping spans.
- **Hybrid Scoring with Reciprocal Rank Fusion (`retriever.py`):**
  - Combines Vector Similarity (`0.38`) + Normalized BM25 (`0.27`) + Field-Weighted Overlap (`0.25`) + Reciprocal Rank Fusion (`0.10`, `k=60`) + Exact Phrase & Act-Qualified Statute Boosts.
  - Prevents cross-Act collisions (`BNS Section 106` vs `Transfer of Property Act Section 106`, `BNSS Section 482` vs `CrPC Section 482`).
  - Prunes noisy trailing citations scoring below `45%` of the top hit.
- **Pre-Compiled Regex Optimization:** Compiling all category, state, vehicle, keyword, and Hinglish patterns at load time reduced query latency from **`97.16 ms/query` → `5.12 ms/query`** (~19x faster on the latest benchmark run).
- **Comparison Engine (`comparison.py`):** Parses English, Hinglish, and Hindi difference queries, independently retrieves both sides, and produces structured Markdown tables using curated verified pairs (e.g., *FIR vs Zero FIR*, *Article 32 vs 226*, *ATM vs UPI*), universal two-document comparison, or same-document clause splitting.
- **Word-Catch Quick Info & Self-Contained Follow-Ups (`pipeline.py`):** Single-word queries (`police`, `helmet`, `atm`, `property`) return concise verified legal summaries plus clickable follow-up questions. Every generated follow-up names its exact topic so clicking any chip returns a grounded answer (`0` broken suggestions out of `241` audited).
- **Multi-Turn Anchor Tracking:** Walks backward through conversation history to stay anchored on the last substantive legal topic across 3+ turn chains.
- **Cross-Category Multi-Law Retrieval:** Queries spanning Traffic + Criminal Law (e.g., *"rash driving accident death"*) automatically retrieve and blend provisions from both **BNS (Sections 281 & 106)** and **MV Act (Section 184)**.
- **Official Helplines & Legacy Crosswalk:** Automatically surfaces verified Indian helplines (`14448` RBI Ombudsman, `1930` Cybercrime, `181` Women, `1098` Childline, `1915` Consumer, `112` Emergency, `15100` NALSA) and a **1 July 2024** IPC/CrPC/IEA → BNS/BNSS/BSA transition note when relevant.

---

## 5. Technology Stack

| Layer | Technology | Role & Justification |
| :--- | :--- | :--- |
| **Frontend (Primary)** | React.js + Tailwind CSS + Vite | Interactive dark-theme AI chat workspace with responsive components and Markdown table rendering |
| **Frontend (Alt Edition)** | HTML5 + CSS3 + Vanilla JS | Standalone lightweight Lumeo-style UI served directly by FastAPI (zero npm build) |
| **Backend API** | Python 3.14 + FastAPI + Pydantic v2 | High-speed typed REST API with automatic Swagger docs (`/docs`) |
| **AI / LLM** | Google Gemini API (`gemini-2.5-flash`) | Plain-English grounded synthesis with `12s` timeout + deterministic RAG offline fallback |
| **Embeddings** | SentenceTransformers / Stemmed TF-IDF | Primary neural embeddings with fast zero-dependency pure-NumPy L2-normalized TF-IDF fallback |
| **Vector Search** | FAISS (`IndexFlatIP`) / NumPy Cosine | Inner-product semantic search with automatic NumPy fallback when FAISS is unavailable |
| **Lexical Ranking** | Custom BM25 + RRF | Length-normalized statutory keyword ranking fused with semantic vector rank |
| **PDF Ingestion** | PyMuPDF (`fitz`) / PyPDF2 | Extracts text from official India Code and MoRTH PDFs into structured JSON |
| **Database** | MySQL 8.0 / SQLite | Relational storage for users, chat history, statutes, penalties, and source metadata |
| **Security** | PBKDF2 + HS256 JWT + Rate Limiter | Secure password hashing, token auth, and per-client sliding-window throttling |
| **Code Quality & Tests** | Ruff + Pytest + FastAPI TestClient | Linting, unit tests, API integration tests, legal accuracy & benchmark gates |
| **Version Control** | Git & GitHub | Tracked at `github.com/MandeepYadav26/LawZAi` (`.env` securely gitignored) |

---

## 6. Verified Legal Dataset Coverage (`75` Records · `184` Chunks)

### Module A: Comprehensive Traffic Law AI (`20` Records · `14` Categories)

| Category | Records | Key Covered Statutes / Rules |
| :--- | :---: | :--- |
| Helmet & Safety | 2 | MV Act Sec 194D (read with Sec 129); CMVR Rule 138 (child safety harness) |
| Glass & Visibility | 1 | CMVR Rule 100 & MV Act Secs 177/190(2); *Avishek Goenka v. Union of India (2012)* |
| Number Plates | 1 | CMVR Rule 50 (HSRP, colour-coded fuel stickers, fancy plates) |
| Vehicle Modifications | 1 | MV Act Secs 190(2) & 194F (modified exhaust, pressure/loud horns) |
| Driving Violations | 3 | MV Act Secs 183 (overspeeding), 184 (dangerous/wrong-side), 185 (drunk driving) |
| Parking | 1 | MV Act Secs 122, 127 & 177A (wrong parking & towing) |
| Traffic Signals | 1 | MV Act Secs 184 & 179 (red light jumping, disobeying traffic police) |
| Vehicle Documents | 2 | MV Act Secs 181 (DL), 192 (RC), 196 (insurance); DigiLocker / mParivahan |
| Pollution | 1 | CMVR Rule 115 & MV Act Sec 190(2) (PUC & emissions) |
| Motorcycle Rules | 1 | MV Act Sec 194C (read with Sec 128 — triple riding) |
| Car Rules | 1 | MV Act Sec 194B (seat belt) & child restraint |
| Commercial Vehicles | 2 | MV Act Secs 194 (goods overloading), 194A & 192A (permits, excess passengers) |
| Road Safety | 2 | MV Act Secs 134/134A (Good Samaritan), 180/187, 189 (racing), 199A (juvenile driving) |
| Other Violations | 1 | MV Act Secs 194E (emergency vehicles/ambulance), 192A & 177A |

### Module B: Complete Indian Legal AI (`55` Records · `20` Categories)

| Category | Records | Highlights |
| :--- | :---: | :--- |
| Criminal Laws | 6 | BNS 2023 (Secs 63–64, 74, 78, 85, 103, 106, 109, 111, 115, 117, 281, 303, 304, 309, 316, 318, 351, 356); NDPS 1985; Arms Act Sec 25 |
| Banking & Financial Laws | 8 | NI Act Sec 138; SARFAESI Sec 13; **RBI Failed ATM/UPI TAT (`T+5`/`T+1`, ₹100/day)**; Zero Liability (`3` working days); DICGC (`₹5 lakh`); Property Docs Return (`30` days, ₹5,000/day); Credit Card Closure (`7` days, ₹500/day); RBI Ombudsman (`14448`) |
| Property & Land Laws | 5 | TPA 1882 Secs 54/106; Registration 1908 Sec 17; HSA 1956 Sec 6; RFCTLARR 2013; RERA 2016 Sec 18; Specific Relief 1963 Sec 6 |
| Marriage & Divorce Laws | 4 | Hindu Marriage Act Sec 13B; Special Marriage Act Sec 28; Senior Citizens Act Secs 4/23; Muslim Women Act 2019 |
| Police & Legal Procedures | 4 | BNSS Secs 173 (Zero/e-FIR), 482 (anticipatory bail); BSA Sec 63 (electronic evidence); *D.K. Basu*; NALSA / Lok Adalat |
| Women's Rights | 3 | PWDVA 2005; Dowry Prohibition Act 1961; POSH Act 2013 |
| Cybercrime & IT Laws | 3 | IT Act 2000 Secs 66, 66C–F, 67/67A/67B, 79; DPDP Act 2023 |
| Children's Rights | 2 | POCSO Act 2012; JJ Act 2015; PCMA 2006; Child Labour Act 1986 |
| Constitutional Rights | 2 | Articles 14, 19, 21, 22, 32 & 226 |
| Consumer Protection Laws | 2 | CPA 2019 Sec 35 (e-Daakhil); Legal Metrology 2009; FSSAI 2006 |
| Business & Corporate Laws | 2 | Companies Act Secs 135/166; MSMED 2006 Secs 15–16; Contract Act; Competition Act |
| Environmental Laws | 2 | EPA 1986 Sec 15; NGT Act 2010; Wild Life Protection Act 1972 |
| Medical & Healthcare Laws | 2 | *Jacob Mathew*; MTP Act 1971/2021; Mental Healthcare Sec 115; PCPNDT 1994 |
| Agricultural Laws | 2 | PPV&FR Act 2001 Sec 39; EC Act 1955; Forest Rights Act 2006 |
| Government & Public Services | 2 | RTI Act 2005; Lokpal Act 2013; RPwD Act 2016 |
| Intellectual Property Laws | 2 | Copyright Act Sec 63; Trade Marks Act 1999; Patents Act 1970 |
| Education Laws | 1 | RTE Act 2009 Secs 12(1)(c) & 13 (25% EWS, capitation fee ban) |
| Employment & Labour Laws | 1 | Gratuity Act 1972 Sec 4(1) & Maternity Benefit Act 1961 Sec 5(3) |
| Taxation Laws | 1 | Income-tax Act Sec 234F & CGST Act Sec 22 |
| Men's Rights | 1 | BNSS Secs 35, 144 & 528; *Arnesh Kumar*; BNS Sec 85 |

---

## 7. Safety, Anti-Hallucination & Responsible AI Controls

1. **Strict Grounding Gate:** Answers are synthesized **only** from retrieved verified records; low-similarity or unrelated queries trigger `uncertainty_fallback` instead of guessing.
2. **Foreign Jurisdiction Guard:** Explicitly declines non-Indian law queries (e.g., *"UK divorce settlement law"*, *"US California speeding ticket"*, *"Dubai traffic fine"*) with an Indian-law-only notice while correctly handling lowercase English pronoun *"us"* and *"India vs UK"* comparisons.
3. **Non-Legal Trap Guard:** Filters shopping, stock-investing, weather, and lifestyle queries lacking legal anchors.
4. **Act-Qualified Disambiguation:** Distinguishes colliding section numbers across Acts (`BNS 106` vs `TPA 106`, `BNSS 482` vs `CrPC 482`, `BSA 63` vs `Copyright 63`, `HSA 6` vs `Specific Relief 6`).
5. **Transparency & Disclaimers:** Every response displays its official source URL(s), `last_verified` date, jurisdiction label, `intent`, calibrated `confidence` score, and non-legal-advice disclaimer.

---

## 8. Testing, Evaluation & Iterative Refinements

| Evaluation Metric | Latest Verified Result |
| :--- | :--- |
| **133-Query Golden Benchmark — Recall@1** | **`107 / 107` (100.0%)** |
| **133-Query Golden Benchmark — Recall@3** | **`107 / 107` (100.0%)** |
| **Mean Reciprocal Rank (MRR)** | **`1.0000`** |
| **Non-Grounded Accuracy** (OOS, Foreign, Greetings, Word-Catch) | **`26 / 26` (100.0%)** |
| **Unseen Paraphrase & Trap Suite** | **`43 / 43` (100.0%)** |
| **Average Retrieval + Synthesis Latency** | **`5.12 ms/query`** (improved from `97.16 ms/query` — **~19x faster**) |
| **Index Build Time (`75` docs · `184` chunks)** | **`405.2 ms`** |
| **Follow-Up Suggestion Audit** (`241` generated chips) | **`0` broken** (fixed from `56` broken generic chips) |
| **Automated Pytest Suite (Root + `LowZAI_Lumeo/`)** | **`28 passed, 0 failed`** in both editions |
| **Ruff Static Lint Check (Root + `LowZAI_Lumeo/`)** | **All checks passed** in both editions |
| **Frontend Production Build (`npm run build`)** | **44 modules transformed · built in 2.67s** |

---

## 9. Limitations & Future Scope (Module C)

### Current Limitations
- Initial knowledge base prioritizes **central Indian legislation** (`75` curated records); detailed state-specific compounding notifications require ongoing expansion.
- Without a live `GEMINI_API_KEY`, responses use `deterministic_rag` formatting rather than conversational LLM paraphrasing.
- Local runtime uses SQLite and TF-IDF by default when MySQL / `sentence-transformers` / `faiss-cpu` are not configured.

### Future Enhancements (Module C)
- **Voice Assistant:** Spoken Hindi/English/regional-language legal queries and audio answers.
- **Full Regional-Language UI & Support:** Marathi, Tamil, Telugu, Bengali, Gujarati, Punjabi, and Kannada.
- **Legal Document Analyzer & Summarizer:** Upload FIRs, notices, or rental agreements to explain clauses in plain language.
- **Automated Legal Updates Pipeline:** Monitor India Code and e-Gazette feeds for new amendments and notifications.
- **Case Law Search:** Expanded High Court & Supreme Court judgment indexing and citation graphs.
- **Cloud Deployment:** Dockerized deployment on AWS / Render with managed MySQL 8.0 and persistent FAISS indices.

---

## 10. Live Demo Script & Viva Q&A Guide

### Suggested 3-Minute Live Demo Flow
1. **Traffic Law:** `What is the fine for black film on car windows?` · `bina helmet bike chalane pe kitna challan hai?` · `हेलमेट चालान`
2. **Comparison Tables:** `what is diffrence between fir and zero fir` · `CrPC 482 vs BNSS 482`
3. **Banking Sector (RBI Rules):** `if bank withdrawal money from atm do not get and after 5 days the bank did not credit back the money to account then` · `difference between atm and upi failed transaction`
4. **Word-Catch Suggestions:** `police`
5. **Anti-Hallucination Proof:** `UK divorce settlement law` · `What is the municipal property tax rate in Mars colony?`
6. **Multi-Turn Follow-Up:** `black film fine` → `Are there any exceptions?` → `And what about repeat offence?`

### Likely Teacher Viva Questions
- **Why RAG instead of training an LLM?** Lower cost, easy updates for law changes (BNS/BNSS/BSA 2023), and verifiable source citations.
- **How do you prevent hallucinations?** Grounding threshold, Act-qualified statute disambiguation, foreign/non-legal guards, `uncertainty_fallback`, and visible source links + `last_verified` dates.
- **Why BM25 + Vector + RRF?** Vector search captures meaning; BM25 nails exact sections (`194D`, `138`, `234F`); RRF stabilizes ranking across both.
- **Can it run offline?** Yes — `deterministic_rag` + pure-NumPy TF-IDF + SQLite runs with zero external API calls.

---

## 11. How to Run the Project

```powershell
# 1. Start Backend API (port 8000)
python -m uvicorn backend.main:app --reload --port 8000

# 2. Start React Dark-Theme Frontend (second terminal, port 5173)
cd frontend
npm run dev

# 3. OR run standalone Lumeo HTML/CSS Edition (serves UI + API at http://localhost:8000)
cd LowZAI_Lumeo
python -m uvicorn backend.main:app --reload --port 8000

# 4. Run Quality & Test Checks
python -m ruff check ai_engine backend tests
python -m pytest -v
```
