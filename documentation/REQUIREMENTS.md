# LowZAI – Project Requirements Specification (SRS)

**Project Name:** LowZAI (AI-Powered Indian Legal Intelligence Platform)  
**Target Country:** India  
**Architecture Approach:** Retrieval-Augmented Generation (RAG)  
**Timeline:** 16 Weeks (4–5 Months)  
**Phase:** Phase 1 – Planning & Requirements Finalization  

---

## 1. Executive Summary & Objective

**LowZAI** is an AI-powered Indian legal information platform that helps citizens understand Indian laws, traffic regulations, penalties, legal rights, and legal procedures through plain-language conversations—without requiring knowledge of legal terminology.

### Core Design Principle
LowZAI is an **AI-powered Indian Legal Information Platform**, not an unconstrained general-purpose chatbot. Every answer must be grounded in verified legal sources (Acts, sections, rules, government notifications, and court judgments) with clear jurisdiction, source citations, and verification dates.

---

## 2. Scope of Coverage

### 2.1 Module A: Comprehensive Traffic Law AI
Covers Central Motor Vehicles Rules (CMVR), the Motor Vehicles Act, 1988 (and amendments), state motor vehicle rules, government notifications, and relevant court judgments across 14 core topics:

| # | Category | Covered Topics |
|---|----------|----------------|
| 1 | Helmet & Safety | Helmet violations, pillion safety, child safety |
| 2 | Glass & Visibility | Black film, tinted glass, curtains, windshield modifications |
| 3 | Number Plates | Fancy plates, missing plates, incorrect fonts, HSRP |
| 4 | Vehicle Modifications | Modified exhaust, horns, headlights, suspension, tyres |
| 5 | Driving Violations | Wrong-side driving, rash driving, overspeeding, drunk driving |
| 6 | Parking | Wrong parking, no-parking zones, footpath parking |
| 7 | Traffic Signals | Red light jumping, illegal U-turns, wrong lanes |
| 8 | Vehicle Documents | RC, DL, insurance, PUC, permits |
| 9 | Pollution | Excessive smoke, noise, emission violations |
| 10 | Motorcycle Rules | Triple riding, illegal modifications, dangerous riding |
| 11 | Car Rules | Seat belts, tinted windows, illegal lighting |
| 12 | Commercial Vehicles | Overloading, permits, fitness certificates |
| 13 | Road Safety | Dangerous overtaking, racing, mobile phone usage |
| 14 | Other Violations | Accident-related duties, traffic obstruction, temporary restrictions |

### 2.2 Module B: Complete Indian Legal AI (20 Categories)
Initial release prioritizes **central legislation**, with progressive expansion to **state-specific** and local rules:

1. Criminal Laws
2. Women's Rights
3. Men's Rights
4. Children's Rights
5. Consumer Protection Laws
6. Property & Land Laws
7. Cybercrime & IT Laws
8. Constitutional Rights
9. Employment & Labour Laws
10. Banking & Financial Laws
11. Marriage & Divorce Laws
12. Education Laws
13. Intellectual Property Laws
14. Business & Corporate Laws
15. Taxation Laws
16. Environmental Laws
17. Medical & Healthcare Laws
18. Agricultural Laws
19. Police & Legal Procedures
20. Government & Public Services

### 2.3 Module C: Future Scope (Post-MVP / Not in Initial 16-Week Build)
- Voice Assistant (voice-based legal queries)
- Full Regional Language UI & Responses (Hindi & regional languages)
- Legal Document Analyzer (user-uploaded PDF/notice analysis)
- Dedicated Case Law Search
- AI Legal Summarizer
- Advanced State-wise Intelligence
- Automated Legal Updates (amendment/notification monitoring)
- Advanced Legal Research Tools

---

## 3. Functional Requirements

### FR-1: Multilingual Query Understanding
- **FR-1.1:** Accept natural-language user questions written in simple English, Hindi, or Hinglish (code-mixed Hindi/English).
- **FR-1.2:** Respond in clear, jargon-free English (with plain-language explanations of legal terms).
- **FR-1.3:** Normalize colloquial queries (e.g., *"black film fine"*, *"helmet challan"*, *"bina PUC gaadi"*) to legal concepts and sections.

### FR-2: Structured Legal Response Format
Where applicable, every AI answer must structure and include:
1. **Applicable Law & Regulations** (Act name, Rules, Notification)
2. **Relevant Legal Provisions** (Section / Subsection numbers)
3. **Supreme Court / High Court Judgments** (where relevant and verified in the knowledge base)
4. **Applicable Penalties** (fine amounts, imprisonment, license suspension/impoundment)
5. **Exceptions** (if any statutory or judicial exceptions apply)
6. **State-Specific Rules** (where applicable, or clearly state central default)
7. **Official Government Sources** (URLs/references to India Code, MoRTH, e-Gazette, SCI, etc.)
8. **Verification Metadata** (`last_verified` date and `jurisdiction`)

### FR-3: RAG & Semantic Search Pipeline
- **FR-3.1:** Classify user queries into Module A (Traffic Law) or one/more of the 20 Module B categories.
- **FR-3.2:** Generate vector embeddings for legal chunks and query text using Sentence Transformers.
- **FR-3.3:** Retrieve top-k relevant chunks from FAISS, with optional filters for `jurisdiction` (Central / State), `category`, and `vehicle_type`.
- **FR-3.4:** Enrich retrieved vector chunks with structured MySQL metadata (exact penalties, amendments, source URLs, `last_verified` dates).
- **FR-3.5:** Generate grounded responses via LLM (Gemini API or compatible open-source LLM) strictly constrained to retrieved context.
- **FR-3.6:** Return a transparent fallback message when a topic is outside the verified knowledge base or lacks sufficient source coverage.

### FR-4: Legal Document Ingestion & Processing
- **FR-4.1:** Extract clean text from official PDFs using PyMuPDF while preserving document and page numbers.
- **FR-4.2:** Parse Act names, section numbers, subsections, penalties, amendment dates, and jurisdictions into structured JSON/MySQL records.
- **FR-4.3:** Split documents into section-aware semantic chunks using LangChain Text Splitters without losing section headers or metadata.
- **FR-4.4:** Track repealed/replaced laws explicitly (e.g., mapping legacy IPC/CrPC/IEA references to Bharatiya Nyaya Sanhita, 2023 / BNSS, 2023 / BSA, 2023 where applicable).

### FR-5: Backend APIs & Authentication
- **FR-5.1:** Provide RESTful FastAPI endpoints for chat/RAG queries, legal category browsing, section search, traffic violation lookup, and health checks.
- **FR-5.2:** Implement user signup, login, and JWT-based authentication with hashed passwords.
- **FR-5.3:** Persist authenticated user chat histories in MySQL.
- **FR-5.4:** Enforce basic API rate limiting and structured error responses.

### FR-6: Frontend Web Application (React + Tailwind CSS)
Develop 6 core pages:
1. **Home Page:** Overview, global legal search bar, category cards, recent legal topics.
2. **AI Chat Page:** Conversational UI, structured legal citations, source links, verification badges, chat history sidebar.
3. **Traffic Law Page:** 14 traffic categories, common violations, vehicle-type & state filters.
4. **Indian Law Page:** All 20 legal categories, subcategories, linked Acts and sections.
5. **Login & Signup Pages:** JWT registration, login, and user profile view.
6. **About Page:** Project mission, official data sources, legal disclaimer.

---

## 4. Non-Functional Requirements

### NFR-1: Legal Safety & Anti-Hallucination Guardrails (Critical)
- **Zero Fabricated Citations:** Never invent Act names, section numbers, or court case citations not present in retrieved verified sources.
- **Zero Unsupported Penalties:** Only state fine amounts or punishments directly backed by retrieved statutory/notification records.
- **Explicit Uncertainty:** Clearly inform users when state-specific variations are unverified or when a query falls outside the indexed dataset.
- **Mandatory Disclaimer:** Clearly state on the UI and in relevant outputs that LowZAI provides **general legal information only, not professional legal advice or representation**.

### NFR-2: Data Integrity & Traceability
- Every indexed legal chunk must carry: `act`, `section`, `category`, `jurisdiction`, `source_url`, and `last_verified`.
- Amendments and government notifications must be linked to their parent Act/Section so outdated penalties are not surfaced as current.

### NFR-3: Security & Privacy
- Store API keys, database credentials, and JWT secrets strictly in environment variables (`.env`, never committed to Git).
- Hash user passwords (e.g., bcrypt/argon2) and validate all inputs via Pydantic schemas.
- Configure strict CORS rules for the React frontend origin.

### NFR-4: Performance & Reliability
- Target end-to-end RAG query latency under 5 seconds for typical queries.
- Handle LLM/API timeouts and database connection errors gracefully with user-friendly fallback responses.

---

## 5. System Architecture & Technology Stack

| Layer | Technology | Responsibility |
|-------|------------|----------------|
| Frontend | React.js + Tailwind CSS | Responsive UI, category explorer, AI chat, auth pages |
| Backend API | Python + FastAPI | REST endpoints, JWT auth, rate limiting, orchestration |
| AI / RAG Engine | LangChain, Sentence Transformers, Gemini API / Open-Source LLM | Query understanding, classification, retrieval, grounded generation |
| Vector Store | FAISS | Semantic similarity search over legal chunks |
| Relational DB | MySQL | Users, chat history, Acts, sections, penalties, amendments, sources |
| PDF & Text Processing | Python + PyMuPDF + Regex | Official PDF extraction and section-level structuring |
| Deployment | Render / AWS + Git/GitHub | Hosting, version control, environment configuration |

### Local Environment Check (Phase 1 Baseline)
During Phase 1 environment verification on the development machine:
- **Python:** `3.14.7` detected *(Note: verify wheel availability for `faiss-cpu`, `torch`, and `pymupdf` before Phase 3/5; Python 3.11 or 3.12 virtual environment is recommended if prebuilt wheels are unavailable for 3.14).*
- **Node.js / npm:** `v24.21.0` / `11.15.0` detected.
- **Git:** `2.52.0` detected.
- **MySQL CLI:** Not yet installed or added to `PATH` (must be installed/configured before Phase 4 database implementation).

---

## 6. Core Database Entities (MySQL)

1. `users` — Account credentials, profile info, timestamps
2. `categories` — Module A & Module B categories and subcategories
3. `jurisdictions` — Central (`India`) and State/UT identifiers
4. `acts` — Act title, short title, year, status (in-force/repealed/replaced)
5. `sections` — Section number, title, legal text, linked `act_id`
6. `subsections` — Detailed clauses under sections
7. `penalties` — Fine amounts, imprisonment terms, compoundable status, vehicle class
8. `amendments` — Amendment history and effective dates
9. `notifications` — Official gazette/ministry notifications (e.g., MoRTH, state transport)
10. `sources` — Official government URLs, document hashes, `last_verified` dates
11. `chat_history` — User sessions, prompts, responses, cited section IDs

---

## 7. Official Data Sources

| Source | Purpose |
|--------|---------|
| [India Code](https://www.indiacode.nic.in/) | Central Acts and official statutory text |
| [Ministry of Road Transport & Highways (MoRTH)](https://morth.nic.in/) | Motor vehicle rules, advisories, traffic notifications |
| [e-Gazette of India](https://egazette.gov.in/) | Official government notifications and amendments |
| [Supreme Court of India](https://www.sci.gov.in/) | Supreme Court judgments |
| [eCourts Services](https://ecourts.gov.in/) | Court procedural and case references |
| [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/) | Cybercrime procedures and guidance |
| [National Consumer Helpline](https://consumerhelpline.gov.in/) | Consumer rights and grievance procedures |

---

## 8. Phase Acceptance Criteria

- **Phase 1 (Week 1):** Requirements signed off, Git repository initialized, folder structure created, dev environment & `.env.example` ready.
- **Phases 2–3 (Weeks 2–4):** Priority central Acts & traffic laws collected with official URLs and parsed into section-level JSON with metadata.
- **Phase 4 (Week 5):** MySQL schema deployed with relational integrity; FAISS index structure initialized.
- **Phases 5–6 (Weeks 6–8):** Embedding pipeline + RAG engine returning cited, non-hallucinated answers on test queries.
- **Phases 7–8 (Weeks 9–11):** Module A (14 traffic topics) and Module B (20 legal categories) integrated with category/jurisdiction filtering.
- **Phases 9–10 (Weeks 12–14):** Full React + FastAPI integration with JWT auth and chat history.
- **Phases 11–12 (Weeks 15–16):** Legal accuracy, hallucination, citation, and API/UI test suites passing; deployed to production with documentation.
