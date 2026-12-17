# LowZAI – 16-Week Development Roadmap

**Project:** LowZAI (AI-Powered Indian Legal Intelligence Platform)  
**Duration:** 16 Weeks (4–5 Months)  
**Approach:** Retrieval-Augmented Generation (RAG)  

---

## Recommended Build Sequence
1. Set up Python, FastAPI basics, and project requirements.
2. Understand and prototype the RAG pipeline.
3. Collect and process official Indian legal documents.
4. Build the MySQL relational knowledge store and FAISS vector index.
5. Develop the AI intelligence engine (retrieval + grounded LLM generation).
6. Validate Module A (Traffic Law AI) before scaling.
7. Expand to Module B (all 20 Indian Legal Categories).
8. Build the React.js + Tailwind CSS frontend.
9. Integrate frontend, FastAPI backend, MySQL, and AI engine.
10. Run legal accuracy, citation, and anti-hallucination testing.
11. Deploy LowZAI to production.

---

## Phase-by-Phase Timeline

| Phase | Weeks | Key Activities | Primary Deliverables |
|-------|-------|----------------|----------------------|
| **1. Planning & Environment Setup** | 1 | Finalize SRS/requirements, set up Python/React/MySQL/Git, establish folder structure | `REQUIREMENTS.md`, `README.md`, folder structure, Git repo |
| **2. Legal Data Collection** | 2–3 | Collect Priority Central Acts, CMVR, traffic notifications, SC judgments from official portals | Categorized raw legal dataset, source inventory |
| **3. Legal Document Processing** | 4 | Extract PDF text (PyMuPDF), parse sections/subsections/penalties, chunk with metadata | Structured section-level JSON dataset |
| **4. Database Development** | 5 | Create MySQL schema (11 core tables) and initialize FAISS vector index structure | `schema.sql`, migrations, FAISS store setup |
| **5. Embeddings & Semantic Search** | 6 | Select Sentence Transformer model, embed legal chunks, implement semantic search | Working embedding & retrieval pipeline |
| **6. RAG-Based AI Engine** | 7–8 | Integrate LLM (Gemini / open-source), prompt templates, category classification, citations, fallbacks | Grounded RAG pipeline |
| **7. Module A: Traffic Law AI** | 9 | Cover all 14 traffic categories, state/vehicle filters, penalty lookup, violation testing | Functional Module A |
| **8. Module B: Complete Indian Legal AI** | 10–11 | Integrate all 20 Indian legal categories and cross-category query routing | Complete Module B knowledge base |
| **9. Frontend Development** | 12–13 | Build Home, AI Chat, Traffic Law, Indian Law, Login/Signup, and About pages | Responsive React + Tailwind UI |
| **10. Backend Integration** | 14 | Connect React to FastAPI, JWT auth, chat history, search APIs, rate limiting | Integrated full-stack app |
| **11. Testing & Legal Accuracy** | 15 | Test accuracy, retrieval recall, citations, hallucinations, state rules, APIs, and UI | Legal accuracy & QA test report |
| **12. Deployment & Documentation** | 16 | Deploy frontend/backend/DB/vector store, configure env vars, finalize docs & demo | Live deployment & final report |

---

## Priority Acts for Initial Data Collection (Phase 2)
- Motor Vehicles Act, 1988 (and Central Motor Vehicles Rules)
- Bharatiya Nyaya Sanhita, 2023
- Bharatiya Nagarik Suraksha Sanhita, 2023
- Bharatiya Sakshya Adhiniyam, 2023
- Constitution of India
- Consumer Protection Act, 2019
- Information Technology Act, 2000
- Protection of Women from Domestic Violence Act, 2005
- Dowry Prohibition Act, 1961
- Hindu Succession Act, 1956
- Hindu Marriage Act, 1955
- Special Marriage Act, 1954
- Right to Information Act, 2005
- Companies Act, 2013
- Copyright Act, 1957
- Environment Protection Act, 1986
