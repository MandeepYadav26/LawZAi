"""Complete Retrieval-Augmented Generation pipeline for LowZAI."""

from __future__ import annotations

import math
import os
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ai_engine.classification.classifier import (
    LegalQueryClassifier,
    QueryClassification,
)
from ai_engine.document_loader.loader import LegalDocument, load_json_dataset
from ai_engine.embeddings.embedder import BaseEmbedder, create_embedder
from ai_engine.prompts.templates import LEGAL_DISCLAIMER, build_rag_prompt
from ai_engine.rag_pipeline.comparison import (
    find_curated_comparison,
    format_curated_table,
    format_same_doc_comparison,
    format_two_doc_comparison,
)
from ai_engine.retrieval.retriever import HybridLegalRetriever, RetrievalResult
from ai_engine.text_processing.processor import (
    LEGAL_STOPWORDS,
    chunk_legal_document,
    detect_conversational_intent,
    detect_foreign_jurisdiction,
    detect_query_intent,
    extract_comparison_sides,
    extract_statute_refs,
    has_legacy_statute_reference,
    is_non_legal_query,
    normalize_hinglish_query,
    normalize_typos,
    stem_token,
)
from ai_engine.vector_store.store import VectorStore

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SUGGESTION_STOPWORDS = LEGAL_STOPWORDS | frozenset(
    {"explain", "india", "indian", "law", "laws", "rule", "rules"}
)

_FOLLOW_UP_TRIGGERS = (
    "exception",
    "exceptions",
    "repeat",
    "subsequent",
    "state",
    "delhi",
    "maharashtra",
    "karnataka",
    "penalty",
    "penalties",
    "fine",
    "punishment",
    "jail",
    "imprisonment",
    "what about",
    "and if",
    "how to",
    "procedure",
    "bail",
    "file a complaint",
    "seek remedy",
    "remedy",
    "this law",
    "this act",
    "this rule",
)

_GENERIC_COMPLAINT_RE = re.compile(
    r"(?:file\s+a\s+complaint|seek\s+remedy|how\s+(?:to|can)\b.*(?:complaint|remedy)).*(?:this\s+(?:law|act|rule)|seek\s+remedy|remedy)",
    re.IGNORECASE,
)


@dataclass
class RAGResponse:
    """Structured legal intelligence output returned by LowZAI."""

    query: str
    normalized_query: str
    module: str
    category: str
    jurisdiction: str
    grounded: bool
    answer_summary: str
    applicable_law: list[str] = field(default_factory=list)
    relevant_provisions: list[str] = field(default_factory=list)
    supreme_court_judgments: list[str] = field(default_factory=list)
    applicable_penalties: list[str] = field(default_factory=list)
    exceptions: list[str] = field(default_factory=list)
    state_specific_rules: list[str] = field(default_factory=list)
    official_sources: list[dict[str, str]] = field(default_factory=list)
    follow_up_suggestions: list[str] = field(default_factory=list)
    last_verified: str | None = None
    disclaimer: str = LEGAL_DISCLAIMER
    citations: list[dict[str, Any]] = field(default_factory=list)
    engine_mode: str = "deterministic_rag"
    intent: str = "general"
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "normalized_query": self.normalized_query,
            "module": self.module,
            "category": self.category,
            "jurisdiction": self.jurisdiction,
            "grounded": self.grounded,
            "answer_summary": self.answer_summary,
            "applicable_law": self.applicable_law,
            "relevant_provisions": self.relevant_provisions,
            "supreme_court_judgments": self.supreme_court_judgments,
            "applicable_penalties": self.applicable_penalties,
            "exceptions": self.exceptions,
            "state_specific_rules": self.state_specific_rules,
            "official_sources": self.official_sources,
            "follow_up_suggestions": self.follow_up_suggestions,
            "last_verified": self.last_verified,
            "disclaimer": self.disclaimer,
            "citations": self.citations,
            "engine_mode": self.engine_mode,
            "intent": self.intent,
            "confidence": self.confidence,
        }


_OFFICIAL_HELPLINES: dict[str, str] = {
    "banking_laws": "14448 (RBI Ombudsman / CMS Helpline) / cms.rbi.org.in | 1930 (Financial/Cyber Fraud)",
    "cyber_laws": "1930 (National Cyber Crime Helpline) / cybercrime.gov.in",
    "education_laws": "1800-180-5522 (UGC National Anti-Ragging Helpline) / helpline@antiragging.in",
    "womens_rights": "181 (Women Helpline) | 112 (Emergency)",
    "childrens_rights": "1098 (Childline India) | 112 (Emergency)",
    "consumer_laws": "1915 (National Consumer Helpline) / consumerhelpline.gov.in",
    "legal_procedures": "112 (Emergency) | 15100 (NALSA Free Legal Aid Helpline)",
}


def _legacy_crosswalk_note(query: str) -> str:
    if has_legacy_statute_reference(query):
        return (
            "*Legacy Law Note: India's new criminal laws — BNS, BNSS, and BSA 2023 — "
            "replaced the IPC, CrPC, and Indian Evidence Act w.e.f. 1 July 2024.*"
        )
    return ""


class LowZAIRAGPipeline:
    """Indexes verified Indian legal documents and serves grounded RAG answers."""

    def __init__(
        self,
        dataset_dir: str | Path,
        prefer_transformer: bool = False,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        gemini_api_key: str | None = None,
        llm_model: str = "gemini-2.5-flash",
    ) -> None:
        self.dataset_dir = Path(dataset_dir)
        self.gemini_api_key = (
            os.getenv("GEMINI_API_KEY", "")
            if gemini_api_key is None
            else gemini_api_key
        )
        self.llm_model = llm_model
        self.classifier = LegalQueryClassifier()
        self.documents: list[LegalDocument] = []
        self.chunks: list[dict[str, Any]] = []
        self.embedder: BaseEmbedder = create_embedder(
            model_name=embedding_model,
            prefer_transformer=prefer_transformer,
        )
        self.vector_store: VectorStore | None = None
        self.retriever: HybridLegalRetriever | None = None
        self.build_index()

    def build_index(self) -> int:
        """Load legal_dataset JSON records, chunk them, embed, and index."""
        self.documents = load_json_dataset(self.dataset_dir)
        self.chunks = []
        for doc in self.documents:
            self.chunks.extend(chunk_legal_document(doc))

        if not self.chunks:
            self.vector_store = VectorStore(dimension=1)
            self.retriever = HybridLegalRetriever(self.embedder, self.vector_store)
            return 0

        texts = [c["text"] for c in self.chunks]
        self.embedder.fit(texts)
        embeddings = self.embedder.embed_documents(texts)
        self.vector_store = VectorStore(dimension=int(embeddings.shape[1]))
        self.vector_store.add(embeddings, self.chunks)
        self.retriever = HybridLegalRetriever(self.embedder, self.vector_store)
        return len(self.chunks)

    def _is_generic_followup(self, text: str) -> bool:
        """True if a turn only asks a follow-up qualifier (e.g. 'Any exceptions?')."""
        lowered = text.lower().strip()
        tokens = [
            t
            for t in _TOKEN_RE.findall(normalize_typos(lowered))
            if t not in _SUGGESTION_STOPWORDS and len(t) >= 2
        ]
        generic_qualifiers = {
            "exception", "exceptions", "exempt", "exemption", "repeat",
            "subsequent", "offence", "offense", "state", "rules", "penalty",
            "penalties", "fine", "punishment", "jail", "imprisonment",
            "more", "details", "again", "next", "this", "that", "there",
            "law", "act", "rule", "citizen", "file", "complaint", "seek",
            "remedy", "delhi", "mumbai", "maharashtra", "karnataka",
        }
        return not tokens or all(t in generic_qualifiers for t in tokens)

    def _expand_with_history(
        self,
        query: str,
        conversation_history: Sequence[dict[str, str]] | None,
    ) -> str:
        if not conversation_history:
            return query
        lowered = query.lower().strip()
        words = lowered.split()
        is_followup = (
            len(words) <= 7
            or any(t in lowered for t in _FOLLOW_UP_TRIGGERS)
            or self._is_generic_followup(query)
        )
        if not is_followup:
            return query

        # Walk backward to find the last substantive topic turn (skips bare
        # follow-ups like "Are there any exceptions?" so 3+ turn chains stay anchored).
        anchor_query = ""
        for turn in reversed(list(conversation_history)):
            candidate = str(turn.get("query", "")).strip()
            if not candidate:
                continue
            if not self._is_generic_followup(candidate):
                anchor_query = candidate
                break
        if not anchor_query:
            anchor_query = str(conversation_history[-1].get("query", "")).strip()
        if not anchor_query:
            return query
        return f"{anchor_query} — {query}"

    def _build_conversational_response(self, query: str, convo_intent: str) -> RAGResponse:
        if convo_intent == "thanks":
            summary = (
                "You're welcome! Ask anytime if you have another question about "
                "**Indian laws, traffic fines, rights, or legal procedures**."
            )
            mode = "assistant_greeting"
        elif convo_intent == "about":
            summary = (
                "**LowZAI** is an AI-powered Indian Legal Intelligence Assistant grounded in "
                "verified public Indian statutes and court judgments.\n\n"
                "- **Traffic Law (14 categories):** Helmet, black film, HSRP, drunk driving, overspeeding, documents, PUC, overloading, and more.\n"
                "- **Indian Law (20 categories):** BNS, BNSS, BSA, Constitution, Cyber/DPDP, Consumer, Property/RERA, Family, Labour, Banking, Tax, RTI, and more.\n"
                "- **Languages:** Simple English, Hinglish, and common **Hindi (Devanagari)** queries."
            )
            mode = "assistant_info"
        else:
            summary = (
                "Hello! I'm **LowZAI**, your Indian Legal Intelligence Assistant. "
                "Ask me anything about **traffic fines, Indian laws, rights, or procedures** "
                "in English, Hinglish, or Hindi."
            )
            mode = "assistant_greeting"

        return RAGResponse(
            query=query,
            normalized_query=query.strip(),
            module="general",
            category="LowZAI Assistant",
            jurisdiction="India",
            grounded=False,
            answer_summary=summary,
            official_sources=[
                {"source": "India Code (Central & State Acts)", "url": "https://www.indiacode.nic.in/"},
                {"source": "Ministry of Road Transport & Highways", "url": "https://morth.nic.in/"},
            ],
            follow_up_suggestions=[
                "What is the fine for black film on car windows?",
                "Bina helmet bike chalane pe kitna challan hai?",
                "Can police refuse to register a Zero FIR?",
                "What is the punishment for cheque bounce under Section 138?",
            ],
            engine_mode=mode,
            intent="general",
            confidence=0.0,
        )

    def _build_general_complaint_response(self, query: str) -> RAGResponse:
        return RAGResponse(
            query=query,
            normalized_query=normalize_typos(query.strip()),
            module="indian_law",
            category="Police & Legal Procedures",
            jurisdiction="India",
            grounded=True,
            answer_summary=(
                "**How to File a Complaint or Seek Legal Remedy in India**\n"
                "Depending on the type of issue, citizens can use these official, free government redressal channels:\n\n"
                "- **Criminal Offences / Police Refusal (BNSS Section 173):** File a **Zero FIR** at any police station (or e-FIR signed within 3 days); escalate refusals to the SP or Magistrate. Emergency: **112**.\n"
                "- **Cyber / Online Fraud:** Report immediately at **cybercrime.gov.in** or call **1930**.\n"
                "- **Banking / ATM / UPI / Card Disputes:** Escalate to the bank's Nodal Officer, then file free at **cms.rbi.org.in** or call **14448** (RBI Ombudsman).\n"
                "- **Defective Goods / Services / E-Commerce:** File via **consumerhelpline.gov.in** (**1915**) or e-Daakhil / Jagriti.\n"
                "- **Women's / Children's Safety:** Women Helpline **181** | Childline **1098**.\n"
                "- **Free Lawyer / Legal Aid:** Contact **NALSA / DLSA** at **15100**."
            ),
            applicable_law=[
                "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)",
                "Consumer Protection Act, 2019",
                "Reserve Bank – Integrated Ombudsman Scheme, 2021",
                "Legal Services Authorities Act, 1987",
            ],
            relevant_provisions=[
                "BNSS Section 173 (Zero FIR & e-FIR)",
                "RBI Integrated Ombudsman (cms.rbi.org.in / 14448)",
                "Consumer Protection Act Section 35 (e-Daakhil / 1915)",
                "NALSA Free Legal Aid (15100)",
            ],
            official_sources=[
                {"source": "India Code (Central & State Acts)", "url": "https://www.indiacode.nic.in/"},
                {"source": "National Cyber Crime Reporting Portal", "url": "https://cybercrime.gov.in/"},
                {"source": "RBI Complaint Management System", "url": "https://cms.rbi.org.in/"},
                {"source": "National Consumer Helpline", "url": "https://consumerhelpline.gov.in/"},
            ],
            follow_up_suggestions=[
                "Can police refuse to register a Zero FIR?",
                "How to file a banking complaint with RBI Ombudsman?",
                "What is the procedure to file a consumer complaint under Section 35?",
                "How can I get a free lawyer through NALSA?",
            ],
            last_verified="2026-12-29",
            engine_mode="deterministic_rag",
            intent="procedure",
            confidence=0.90,
        )

    def answer(
        self,
        query: str,
        top_k: int = 3,
        jurisdiction_override: str | None = None,
        module_override: str | None = None,
        category_override: str | None = None,
        vehicle_type_override: str | None = None,
        conversation_history: Sequence[dict[str, str]] | None = None,
    ) -> RAGResponse:
        """Run query understanding, classification, retrieval, and grounded synthesis."""
        convo_intent = detect_conversational_intent(query)
        if convo_intent:
            return self._build_conversational_response(query, convo_intent)

        is_generic_complaint = bool(_GENERIC_COMPLAINT_RE.search(normalize_typos(query)))
        if is_generic_complaint and not conversation_history:
            return self._build_general_complaint_response(query)

        if is_non_legal_query(query):
            return RAGResponse(
                query=query,
                normalized_query=query.strip(),
                module="general",
                category="General Indian Law",
                jurisdiction="India",
                grounded=False,
                answer_summary=(
                    "LowZAI answers questions about **Indian laws, traffic rules, penalties, "
                    "rights, and legal procedures**. This question appears to be outside legal "
                    "information (e.g., shopping, investing, weather, or general advice), so I "
                    "have not cited an unrelated statute.\n\n"
                    "If you meant a legal question (like a tax, consumer, or motor vehicle rule), "
                    "please rephrase mentioning the legal issue."
                ),
                official_sources=[
                    {"source": "India Code (Central & State Acts)", "url": "https://www.indiacode.nic.in/"},
                    {"source": "Ministry of Road Transport & Highways", "url": "https://morth.nic.in/"},
                ],
                follow_up_suggestions=[
                    "What is the fine for black film on car windows?",
                    "Can police refuse to register a Zero FIR?",
                    "What is the late fee for ITR under Section 234F?",
                ],
                engine_mode="uncertainty_fallback",
                intent="general",
                confidence=0.0,
            )

        foreign_country = detect_foreign_jurisdiction(query)
        if foreign_country and not jurisdiction_override:
            return RAGResponse(
                query=query,
                normalized_query=normalize_hinglish_query(query),
                module="general",
                category="Jurisdiction Notice",
                jurisdiction=foreign_country,
                grounded=False,
                answer_summary=(
                    f"LowZAI covers **Indian law** only. Your question appears to ask about "
                    f"**{foreign_country}** law, so I have not cited Indian statutes to avoid giving "
                    "misleading legal information.\n\n"
                    "If you want to know the corresponding rule under **Indian law**, please rephrase "
                    "your question specifying India (e.g., *\"What is the divorce law in India?\"*)."
                ),
                official_sources=[
                    {"source": "India Code (Central & State Acts)", "url": "https://www.indiacode.nic.in/"},
                    {"source": "Ministry of Road Transport & Highways", "url": "https://morth.nic.in/"},
                    {"source": "e-Gazette of India", "url": "https://egazette.gov.in/"},
                ],
                follow_up_suggestions=[
                    "What is mutual consent divorce law in India under Section 13B?",
                    "What is the overspeeding fine in India under MV Act Section 183?",
                    "Can police refuse to register a Zero FIR in India?",
                ],
                engine_mode="uncertainty_fallback",
                intent=detect_query_intent(query),
                confidence=0.0,
            )

        contextual_query = self._expand_with_history(query, conversation_history)
        normalized = normalize_hinglish_query(contextual_query)
        intent = detect_query_intent(query)
        comparison_sides = extract_comparison_sides(query)
        if comparison_sides:
            comp_resp = self._answer_comparison(
                query=query,
                normalized=normalized,
                sides=comparison_sides,
                jurisdiction_override=jurisdiction_override,
                conversation_history=conversation_history,
            )
            if comp_resp is not None:
                return comp_resp

        classification: QueryClassification = self.classifier.classify(normalized)

        target_jurisdiction = jurisdiction_override or classification.jurisdiction
        # Allow cross-module retrieval automatically when the query spans Traffic + Indian Law
        # (unless the caller explicitly pinned a module filter).
        if module_override:
            target_module: str | None = module_override
        elif classification.cross_module or classification.module == "general":
            target_module = None
        else:
            target_module = classification.module

        assert self.retriever is not None
        hits = self.retriever.retrieve(
            normalized,
            top_k=top_k,
            module_filter=target_module,
            category_slug=category_override,
            vehicle_type=vehicle_type_override,
            jurisdiction=target_jurisdiction,
        )

        # Fallback: relax module/category/vehicle filters if strictly scoped search came up empty
        if not hits and (target_module or category_override or vehicle_type_override):
            hits = self.retriever.retrieve(
                normalized,
                top_k=top_k,
                jurisdiction=target_jurisdiction,
            )

        # If a cross-module query was dominated by one module in top_k, pull the best hit
        # from the opposite module if it genuinely matches so citizens see both laws together.
        if (
            hits
            and classification.cross_module
            and not module_override
            and not category_override
            and top_k >= 2
        ):
            represented_modules = {str(h.metadata.get("module")) for h in hits}
            other_module = (
                "indian_law" if classification.module == "traffic_law" else "traffic_law"
            )
            if other_module not in represented_modules:
                extra_hits = self.retriever.retrieve(
                    normalized,
                    top_k=1,
                    module_filter=other_module,
                    jurisdiction=target_jurisdiction,
                )
                if extra_hits and extra_hits[0].combined_score >= 0.28:
                    hits = sorted(
                        [*hits[: top_k - 1], extra_hits[0]],
                        key=lambda h: h.combined_score,
                        reverse=True,
                    )

        if not hits:
            if is_generic_complaint:
                return self._build_general_complaint_response(query)
            return self._build_ungrounded_response(
                query, normalized, classification, target_jurisdiction, intent=intent
            )

        return self._build_grounded_response(
            query,
            normalized,
            classification,
            target_jurisdiction,
            hits,
            conversation_history=conversation_history,
            intent=intent,
        )

    def _analyze_and_match_docs(
        self,
        query: str,
        normalized: str,
        classification: QueryClassification,
        max_docs: int = 5,
    ) -> list[tuple[float, LegalDocument, list[str]]]:
        """Catch legal keywords/stems in a query and rank matching verified Indian law records."""
        fixed_query = normalize_typos(query.lower())
        raw_tokens = _TOKEN_RE.findall(fixed_query)
        meaningful_tokens = [
            t for t in raw_tokens if t not in _SUGGESTION_STOPWORDS and len(t) >= 2
        ]
        if not meaningful_tokens:
            return []

        norm_tokens = [
            t
            for t in _TOKEN_RE.findall(normalize_typos(normalized.lower()))
            if t not in _SUGGESTION_STOPWORDS and len(t) >= 2
        ]
        search_terms = list(dict.fromkeys(meaningful_tokens + norm_tokens))
        stemmed_search = {stem_token(t) for t in search_terms if len(t) >= 4}
        raw_meaningful_set = set(meaningful_tokens)

        # Vector similarity boost (soft ranking even when below strict grounding threshold)
        sim_by_id: dict[str, float] = {}
        if self.vector_store and self.vector_store.chunks:
            try:
                q_vec = self.embedder.embed_query(normalized)
                for hit in self.vector_store.search(q_vec, top_k=len(self.vector_store.chunks)):
                    doc_id = str(hit.metadata.get("id", ""))
                    if doc_id and hit.score > sim_by_id.get(doc_id, 0.0):
                        sim_by_id[doc_id] = hit.score
            except Exception:
                pass

        scored: list[tuple[float, LegalDocument, list[str]]] = []
        for doc in self.documents:
            topic_l = doc.topic.lower()
            category_l = doc.category.lower()
            act_l = doc.act.lower()
            section_l = doc.section.lower()
            kw_l = " ".join(doc.keywords).lower()
            summary_l = f"{doc.summary} {doc.legal_text}".lower()

            score = 0.0
            direct_term_hit = False
            matched_words: list[str] = []
            for term in search_terms:
                pat = (
                    rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])"
                    if len(term) <= 4
                    else rf"(?<![a-z0-9]){re.escape(term)}"
                )
                hit_this = False
                if re.search(pat, kw_l):
                    score += 4.0
                    hit_this = True
                if re.search(pat, topic_l):
                    score += 3.5
                    hit_this = True
                if re.search(pat, category_l):
                    score += 2.5
                    hit_this = True
                if re.search(pat, act_l) or re.search(pat, section_l):
                    score += 2.0
                    hit_this = True
                if re.search(pat, summary_l):
                    score += 1.2
                    hit_this = True
                if hit_this:
                    direct_term_hit = True
                    # Prefer echoing original user words first, then canonical legal terms
                    if term in raw_meaningful_set or len(matched_words) < 3:
                        if term not in matched_words:
                            matched_words.append(term)

            # Stem fallback for longer words (e.g. "arrested" -> "arrest", "properties" -> "property")
            if not direct_term_hit and stemmed_search:
                high_stems = {
                    stem_token(tok)
                    for tok in _TOKEN_RE.findall(f"{topic_l} {category_l} {kw_l}")
                    if len(tok) >= 4
                }
                stem_overlap = stemmed_search & high_stems
                if stem_overlap:
                    score += 2.6 * len(stem_overlap)
                    direct_term_hit = True
                    for raw_t in meaningful_tokens:
                        if stem_token(raw_t) in stem_overlap and raw_t not in matched_words:
                            matched_words.append(raw_t)

            if (
                classification.category_slug
                and doc.category_slug == classification.category_slug
                and direct_term_hit
            ):
                score += 1.5

            if direct_term_hit:
                score += sim_by_id.get(doc.doc_id, 0.0) * 3.0
                scored.append((score, doc, matched_words))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:max_docs]

    def _analyze_and_suggest_questions(
        self,
        query: str,
        normalized: str,
        classification: QueryClassification,
        max_suggestions: int = 5,
    ) -> list[str]:
        """Analyze query terms (with typo & stem awareness) to generate relevant questions."""
        matches = self._analyze_and_match_docs(
            query, normalized, classification, max_docs=max_suggestions
        )
        suggestions: list[str] = []
        seen_questions: set[str] = set()
        for _, doc, _ in matches:
            question = self._format_suggestion_question(doc)
            if question.lower() in seen_questions:
                continue
            seen_questions.add(question.lower())
            suggestions.append(question)
            if len(suggestions) >= max_suggestions:
                break
        return suggestions

    @staticmethod
    def _format_suggestion_question(doc: LegalDocument) -> str:
        """Turn a matched LegalDocument into a concise, natural user question."""
        topic = doc.topic.strip()
        if doc.module == "traffic_law" and doc.penalties.get("first_offense"):
            return f"What is the fine and rule for {topic}?"
        short_act = doc.act.split("(")[0].split("&")[0].strip()
        if "safeguard" in topic.lower() or "right" in topic.lower() or "protection" in topic.lower():
            return f"What are my rights regarding {topic}?"
        if doc.section and len(doc.section) <= 28:
            return f"Explain {topic} ({doc.section}) under {short_act}?"
        return f"What does Indian law say about {topic}?"

    @staticmethod
    def _format_doc_brief(doc: LegalDocument) -> str:
        """Build a concise 1-line verified summary + optional traffic fine for a matched law."""
        short_act = doc.act.split("(")[0].strip()
        summary = (doc.summary or doc.legal_text or "").strip()
        if len(summary) > 195:
            summary = summary[:192].rsplit(" ", 1)[0].rstrip(",;:") + "..."
        line = f"- **{short_act} — {doc.section}:** {summary}"
        first_pen = str((doc.penalties or {}).get("first_offense") or "").strip()
        if doc.module == "traffic_law" and first_pen:
            line += f" *(Penalty: {first_pen})*"
        return line

    def _build_ungrounded_response(
        self,
        query: str,
        normalized: str,
        classification: QueryClassification,
        jurisdiction: str,
        intent: str = "general",
    ) -> RAGResponse:
        fixed_lower = normalize_typos(query.lower())
        raw_tokens = _TOKEN_RE.findall(fixed_lower)
        meaningful_tokens = [
            t for t in raw_tokens if t not in _SUGGESTION_STOPWORDS and len(t) >= 2
        ]
        has_statute = bool(extract_statute_refs(fixed_lower))
        is_broad_keyword_query = 1 <= len(meaningful_tokens) <= 2 and not has_statute
        has_hinglish_expansion = "|" in normalized

        matched_entries: list[tuple[float, LegalDocument, list[str]]] = []
        if is_broad_keyword_query:
            matched_entries = self._analyze_and_match_docs(
                query, normalized, classification, max_docs=5
            )
        elif meaningful_tokens and not has_statute and has_hinglish_expansion:
            # For 3+ word citizen queries where everyday phrase/word expansion matched a real law
            # (e.g., "someone threatening me on phone", "neighbor playing loud music"),
            # share quick verified info from the matched statutes.
            candidates = self._analyze_and_match_docs(
                query, normalized, classification, max_docs=4
            )
            if candidates and candidates[0][0] >= 7.0:
                matched_entries = candidates

        if matched_entries:
            # Echo the user's caught words cleanly (preferring original tokens)
            raw_set = set(meaningful_tokens)
            caught_words: list[str] = []
            for _, _, words in matched_entries[:3]:
                for w in words:
                    if w in raw_set and w not in caught_words:
                        caught_words.append(w)
            if not caught_words:
                for w in matched_entries[0][2]:
                    if w not in caught_words:
                        caught_words.append(w)
            caught_label = ", ".join(f"**{w}**" for w in caught_words[:3])

            info_lines = "\n".join(
                self._format_doc_brief(doc) for _, doc, _ in matched_entries[:3]
            )

            related_questions: list[str] = []
            seen_questions: set[str] = set()
            for _, doc, _ in matched_entries:
                q_text = self._format_suggestion_question(doc)
                if q_text.lower() in seen_questions:
                    continue
                seen_questions.add(q_text.lower())
                related_questions.append(q_text)
            q_bullets = "\n".join(f"- {q}" for q in related_questions)

            # Collect authentic official sources from the matched verified records
            matched_sources: list[dict[str, str]] = []
            seen_src: set[str] = set()
            for _, doc, _ in matched_entries[:3]:
                key = f"{doc.source}|{doc.source_url}"
                if doc.source and key not in seen_src:
                    seen_src.add(key)
                    matched_sources.append({"source": doc.source, "url": doc.source_url})
            if not matched_sources:
                matched_sources = [
                    {"source": "India Code (Central & State Acts)", "url": "https://www.indiacode.nic.in/"},
                    {"source": "Ministry of Road Transport & Highways", "url": "https://morth.nic.in/"},
                ]

            return RAGResponse(
                query=query,
                normalized_query=normalized,
                module=classification.module if classification.module != "general" else matched_entries[0][1].module,
                category=classification.category if classification.module != "general" else matched_entries[0][1].category,
                jurisdiction=jurisdiction,
                grounded=False,
                answer_summary=(
                    f"I caught {caught_label} in your query. Here is quick verified information from Indian laws related to it:\n\n"
                    f"{info_lines}\n\n"
                    f"**Questions you can ask next:**\n{q_bullets}\n\n"
                    "Click any suggested question below, or ask more specifically for full penalties, exceptions, and citations."
                ),
                official_sources=matched_sources,
                follow_up_suggestions=related_questions,
                engine_mode="topic_suggestions",
                intent=intent,
                confidence=0.0,
            )

        return RAGResponse(
            query=query,
            normalized_query=normalized,
            module=classification.module,
            category=classification.category,
            jurisdiction=jurisdiction,
            grounded=False,
            answer_summary=(
                "I could not find a verified statutory record matching your question in the "
                "current LowZAI knowledge base.\n\n"
                "To avoid fabricating Indian legal sections or penalty amounts, I have not "
                "guessed an answer. Please check the official government portals below or "
                "rephrase with the specific Act, topic, or violation."
            ),
            official_sources=[
                {"source": "India Code (Central & State Acts)", "url": "https://www.indiacode.nic.in/"},
                {"source": "Ministry of Road Transport & Highways", "url": "https://morth.nic.in/"},
                {"source": "e-Gazette of India", "url": "https://egazette.gov.in/"},
            ],
            follow_up_suggestions=[
                "What is the fine for black film on car windows?",
                "Can police refuse to register a Zero FIR?",
                "What is the penalty for driving without PUC or insurance?",
            ],
            engine_mode="uncertainty_fallback",
            intent=intent,
            confidence=0.0,
        )

    def _build_follow_ups(
        self,
        primary: dict[str, Any],
        query: str = "",
        normalized: str = "",
        classification: QueryClassification | None = None,
    ) -> list[str]:
        topic = str(primary.get("topic") or primary.get("section") or "this rule")
        suggestions: list[str] = []
        if primary.get("exceptions"):
            suggestions.append(f"What are the exceptions for {topic}?")
        if primary.get("penalties", {}).get("subsequent_offense") not in (None, "", "N/A"):
            suggestions.append(f"What is the repeat offence penalty for {topic}?")

        # If query is a short/broad keyword, also surface related Indian law questions
        meaningful = [
            t
            for t in _TOKEN_RE.findall(normalize_typos(query.lower()))
            if t not in _SUGGESTION_STOPWORDS and len(t) >= 2
        ]
        if len(meaningful) <= 2 and classification is not None:
            related_qs = self._analyze_and_suggest_questions(
                query, normalized, classification, max_suggestions=5
            )
            primary_q_lower = topic.lower()
            for rq in related_qs:
                if primary_q_lower not in rq.lower() and rq not in suggestions:
                    suggestions.append(rq)
                    if len(suggestions) >= 4:
                        return suggestions

        if primary.get("module") == "traffic_law":
            suggestions.append("Are DigiLocker and mParivahan documents legally valid during checks?")
        else:
            suggestions.append(f"How can a citizen file a complaint or seek remedy for {topic}?")
        return suggestions[:4]

    def _answer_comparison(
        self,
        query: str,
        normalized: str,
        sides: tuple[str, str],
        jurisdiction_override: str | None = None,
        conversation_history: Sequence[dict[str, str]] | None = None,
    ) -> RAGResponse | None:
        """Retrieve both sides of a difference query and synthesize a true side-by-side answer."""
        assert self.retriever is not None
        side_a, side_b = sides
        norm_a = normalize_hinglish_query(side_a)
        norm_b = normalize_hinglish_query(side_b)
        classification = self.classifier.classify(normalized)
        target_jurisdiction = jurisdiction_override or classification.jurisdiction

        hits_a = self.retriever.retrieve(
            norm_a,
            top_k=2,
            jurisdiction=target_jurisdiction,
            allow_single_word=True,
        )
        hits_b = self.retriever.retrieve(
            norm_b,
            top_k=2,
            jurisdiction=target_jurisdiction,
            allow_single_word=True,
        )

        # Fallback: retrieve combined query if either side alone yielded nothing
        if not hits_a and not hits_b:
            return None
        if not hits_a:
            hits_a = hits_b[:1]
        if not hits_b:
            hits_b = hits_a[:1]

        # Collect unique hits across both sides (preserving order)
        combined_hits: list[RetrievalResult] = []
        seen_ids: set[str] = set()
        for h in (*hits_a[:1], *hits_b[:1], *hits_a[1:], *hits_b[1:]):
            rid = str(h.metadata.get("id", h.chunk_id))
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
            combined_hits.append(h)
            if len(combined_hits) >= 3:
                break

        hit_a = hits_a[0]
        hit_b = hits_b[0]
        id_a = str(hit_a.metadata.get("id", ""))
        id_b = str(hit_b.metadata.get("id", ""))

        # Try Gemini LLM first when configured (passing explicit comparison instruction)
        engine_mode = "deterministic_rag"
        summary_text = ""
        if self.gemini_api_key and not self.gemini_api_key.startswith("replace-"):
            prompt = build_rag_prompt(
                query,
                normalized,
                combined_hits,
                conversation_history=conversation_history,
                intent="comparison",
                comparison_sides=sides,
            )
            try:
                from google import genai

                client = genai.Client(api_key=self.gemini_api_key)
                resp = client.models.generate_content(model=self.llm_model, contents=prompt)
                if getattr(resp, "text", None):
                    summary_text = str(resp.text).strip()
                    engine_mode = "gemini_rag"
            except Exception:
                try:
                    import google.generativeai as legacy_genai

                    legacy_genai.configure(api_key=self.gemini_api_key)
                    model = legacy_genai.GenerativeModel(self.llm_model)
                    resp = model.generate_content(prompt, request_options={"timeout": 12})
                    if getattr(resp, "text", None):
                        summary_text = str(resp.text).strip()
                        engine_mode = "gemini_legacy_rag"
                except Exception:
                    pass

        if not summary_text:
            curated = find_curated_comparison(side_a, side_b)
            if curated:
                summary_text = format_curated_table(*curated)
            elif id_a != id_b:
                summary_text = format_two_doc_comparison(side_a, side_b, hit_a, hit_b)
            else:
                summary_text = format_same_doc_comparison(side_a, side_b, hit_a)

            helpline = _OFFICIAL_HELPLINES.get(str(hit_a.metadata.get("category_slug") or ""))
            if not helpline:
                helpline = _OFFICIAL_HELPLINES.get(str(hit_b.metadata.get("category_slug") or ""))
            if helpline:
                summary_text += f"\n\n- **Official Helpline:** {helpline}"
            crosswalk = _legacy_crosswalk_note(query)
            if crosswalk:
                summary_text += f"\n\n{crosswalk}"

        # Build structured response metadata from all retrieved comparison sources
        applicable_law: list[str] = []
        provisions: list[str] = []
        judgments: list[str] = []
        penalties: list[str] = []
        exceptions: list[str] = []
        state_rules: list[str] = []
        sources: list[dict[str, str]] = []
        citations: list[dict[str, Any]] = []
        verified_dates: list[str] = []
        seen_sources: set[str] = set()

        for hit in combined_hits:
            meta = hit.metadata
            act = str(meta.get("act", ""))
            sec = str(meta.get("section", ""))
            if act and act not in applicable_law:
                applicable_law.append(act)
            prov = f"{act} — {sec}" if act and sec else sec or act
            if prov and prov not in provisions:
                provisions.append(prov)
            for j in meta.get("judgments") or []:
                if j not in judgments:
                    judgments.append(j)
            pen_dict = meta.get("penalties") or {}
            if pen_dict.get("first_offense"):
                penalties.append(f"{sec} (First offence): {pen_dict['first_offense']}")
            exc = str(meta.get("exceptions") or "").strip()
            if exc and exc not in exceptions:
                exceptions.append(exc)
            sr = str(meta.get("state_specific_rules") or "").strip()
            if sr and sr not in state_rules:
                state_rules.append(sr)
            src_name = str(meta.get("source") or "")
            src_url = str(meta.get("source_url") or "")
            src_key = f"{src_name}|{src_url}"
            if src_key not in seen_sources and src_name:
                seen_sources.add(src_key)
                sources.append({"source": src_name, "url": src_url})
            if meta.get("last_verified"):
                verified_dates.append(str(meta["last_verified"]))
            citations.append(
                {
                    "id": meta.get("id"),
                    "act": act,
                    "section": sec,
                    "category": meta.get("category"),
                    "jurisdiction": meta.get("jurisdiction"),
                    "source_url": src_url,
                    "last_verified": meta.get("last_verified"),
                    "relevance_score": round(hit.combined_score, 4),
                }
            )

        best_score = max(hit_a.combined_score, hit_b.combined_score)
        confidence = round(min(0.98, max(0.35, 1.0 - math.exp(-1.75 * best_score))), 2)
        follow_ups = [
            f"What is the penalty or legal effect for {side_a.strip()}?",
            f"What are the exceptions for {side_b.strip()}?",
            f"How can a citizen file a complaint or seek remedy for {side_a.strip()}?",
        ]

        return RAGResponse(
            query=query,
            normalized_query=normalized,
            module=str(hit_a.metadata.get("module") or classification.module),
            category=str(hit_a.metadata.get("category") or classification.category),
            jurisdiction=target_jurisdiction,
            grounded=True,
            answer_summary=summary_text,
            applicable_law=applicable_law,
            relevant_provisions=provisions,
            supreme_court_judgments=judgments,
            applicable_penalties=penalties,
            exceptions=exceptions,
            state_specific_rules=state_rules,
            official_sources=sources,
            follow_up_suggestions=follow_ups,
            last_verified=max(verified_dates) if verified_dates else None,
            citations=citations,
            engine_mode=engine_mode,
            intent="comparison",
            confidence=confidence,
        )

    def _build_grounded_response(
        self,
        query: str,
        normalized: str,
        classification: QueryClassification,
        jurisdiction: str,
        hits: list[RetrievalResult],
        conversation_history: Sequence[dict[str, str]] | None = None,
        intent: str = "general",
    ) -> RAGResponse:
        applicable_law: list[str] = []
        provisions: list[str] = []
        judgments: list[str] = []
        penalties: list[str] = []
        exceptions: list[str] = []
        state_rules: list[str] = []
        sources: list[dict[str, str]] = []
        citations: list[dict[str, Any]] = []
        verified_dates: list[str] = []

        seen_sources: set[str] = set()
        for hit in hits:
            meta = hit.metadata
            act = str(meta.get("act", ""))
            sec = str(meta.get("section", ""))
            if act and act not in applicable_law:
                applicable_law.append(act)
            prov = f"{act} — {sec}" if act and sec else sec or act
            if prov and prov not in provisions:
                provisions.append(prov)

            for j in meta.get("judgments") or []:
                if j not in judgments:
                    judgments.append(j)

            pen_dict = meta.get("penalties") or {}
            first_off = pen_dict.get("first_offense")
            sub_off = pen_dict.get("subsequent_offense")
            if first_off:
                penalties.append(f"{sec} (First offence): {first_off}")
            if sub_off and sub_off not in ("N/A",):
                penalties.append(f"{sec} (Subsequent): {sub_off}")

            exc = str(meta.get("exceptions") or "").strip()
            if exc and exc not in exceptions:
                exceptions.append(exc)

            sr = str(meta.get("state_specific_rules") or "").strip()
            if sr and sr not in state_rules:
                state_rules.append(sr)

            src_name = str(meta.get("source") or "")
            src_url = str(meta.get("source_url") or "")
            src_key = f"{src_name}|{src_url}"
            if src_key not in seen_sources and src_name:
                seen_sources.add(src_key)
                sources.append({"source": src_name, "url": src_url})

            if meta.get("last_verified"):
                verified_dates.append(str(meta["last_verified"]))

            citations.append(
                {
                    "id": meta.get("id"),
                    "act": act,
                    "section": sec,
                    "category": meta.get("category"),
                    "jurisdiction": meta.get("jurisdiction"),
                    "source_url": src_url,
                    "last_verified": meta.get("last_verified"),
                    "relevance_score": round(hit.combined_score, 4),
                }
            )

        primary = hits[0].metadata
        cross_note = ""
        distinct_modules = {str(h.metadata.get("module")) for h in hits}
        if len(distinct_modules) > 1:
            cross_note = (
                "This query spans multiple Indian legal domains (both Traffic Law and General/Criminal Law). "
                "Briefly cover each applicable provision separately."
            )

        summary_text, engine_mode = self._generate_answer_text(
            query,
            normalized,
            hits,
            primary,
            conversation_history=conversation_history,
            intent=intent,
            cross_category_note=cross_note,
        )

        detected_module = str(primary.get("module") or classification.module)
        detected_category = str(primary.get("category") or classification.category)
        # Smoothly calibrate hybrid combined_score into [0.25, 0.98] without pinning at 0.99
        confidence = round(
            min(0.98, max(0.25, 1.0 - math.exp(-1.75 * hits[0].combined_score))),
            2,
        )

        return RAGResponse(
            query=query,
            normalized_query=normalized,
            module=detected_module,
            category=detected_category,
            jurisdiction=jurisdiction,
            grounded=True,
            answer_summary=summary_text,
            applicable_law=applicable_law,
            relevant_provisions=provisions,
            supreme_court_judgments=judgments,
            applicable_penalties=penalties,
            exceptions=exceptions,
            state_specific_rules=state_rules,
            official_sources=sources,
            follow_up_suggestions=self._build_follow_ups(
                primary,
                query=query,
                normalized=normalized,
                classification=classification,
            ),
            last_verified=max(verified_dates) if verified_dates else None,
            citations=citations,
            engine_mode=engine_mode,
            intent=intent,
            confidence=confidence,
        )

    def _generate_answer_text(
        self,
        query: str,
        normalized: str,
        hits: list[RetrievalResult],
        primary: dict[str, Any],
        conversation_history: Sequence[dict[str, str]] | None = None,
        intent: str = "general",
        cross_category_note: str = "",
    ) -> tuple[str, str]:
        if self.gemini_api_key and not self.gemini_api_key.startswith("replace-"):
            prompt = build_rag_prompt(
                query,
                normalized,
                hits,
                conversation_history=conversation_history,
                intent=intent,
                cross_category_note=cross_category_note,
            )
            try:
                from google import genai

                client = genai.Client(api_key=self.gemini_api_key)
                resp = client.models.generate_content(
                    model=self.llm_model,
                    contents=prompt,
                )
                if getattr(resp, "text", None):
                    return str(resp.text).strip(), "gemini_rag"
            except Exception:
                try:
                    import google.generativeai as legacy_genai

                    legacy_genai.configure(api_key=self.gemini_api_key)
                    model = legacy_genai.GenerativeModel(self.llm_model)
                    resp = model.generate_content(
                        prompt,
                        request_options={"timeout": 12},
                    )
                    if getattr(resp, "text", None):
                        return str(resp.text).strip(), "gemini_legacy_rag"
                except Exception:
                    pass

        # Intent-aware, strictly-grounded deterministic markdown synthesis
        act = str(primary.get("act") or "")
        sec = str(primary.get("section") or "")
        summary = str(primary.get("summary") or primary.get("legal_text") or "")

        blocks = [f"**{act} — {sec}**\n{summary}"]
        bullet_items: dict[str, str] = {}

        penalties = primary.get("penalties") or {}
        if penalties.get("first_offense"):
            bullet_items["penalty"] = f"- **Penalty / Legal Effect:** {penalties['first_offense']}"
        if penalties.get("subsequent_offense") not in (None, "", "N/A"):
            bullet_items["subsequent"] = f"- **Subsequent Offence:** {penalties['subsequent_offense']}"
        if primary.get("judgments"):
            bullet_items["judgments"] = f"- **Supreme Court Ruling:** {'; '.join(primary['judgments'])}"
        if primary.get("exceptions"):
            bullet_items["exceptions"] = f"- **Exceptions:** {primary['exceptions']}"
        if primary.get("state_specific_rules"):
            bullet_items["state"] = f"- **Jurisdiction / State Note:** {primary['state_specific_rules']}"
        helpline = _OFFICIAL_HELPLINES.get(str(primary.get("category_slug") or ""))
        if helpline:
            bullet_items["helpline"] = f"- **Official Helpline:** {helpline}"

        # Prioritize the bullet the user actually asked about
        intent_order = {
            "exceptions": ("exceptions", "penalty", "subsequent", "judgments", "state", "helpline"),
            "state_rules": ("state", "penalty", "subsequent", "exceptions", "judgments", "helpline"),
            "rights": ("judgments", "exceptions", "penalty", "subsequent", "state", "helpline"),
            "penalty": ("penalty", "subsequent", "exceptions", "judgments", "state", "helpline"),
        }.get(intent, ("penalty", "subsequent", "judgments", "exceptions", "state", "helpline"))

        ordered_bullets = [bullet_items[key] for key in intent_order if key in bullet_items]
        if ordered_bullets:
            blocks.append("\n".join(ordered_bullets))

        if len(hits) > 1:
            is_compound = bool(re.search(r"\b(and|aur|or|plus|both)\b", query.lower()))
            secondary_hits = [
                h for h in hits[1:] if h.metadata.get("id") != primary.get("id")
            ]
            if secondary_hits and is_compound:
                # For multi-topic compound questions (e.g., "helmet fine and seat belt fine"),
                # include concise verified summary + penalty for each additional matched provision.
                extra_lines = []
                for h in secondary_hits[:2]:
                    m = h.metadata
                    short_act = str(m.get("act") or "").split("(")[0].strip()
                    sec_label = str(m.get("section") or "")
                    sec_sum = str(m.get("summary") or "").strip()
                    if len(sec_sum) > 165:
                        sec_sum = sec_sum[:162].rsplit(" ", 1)[0].rstrip(",;:") + "..."
                    first_pen = str((m.get("penalties") or {}).get("first_offense") or "").strip()
                    line = f"- **{short_act} — {sec_label}:** {sec_sum}"
                    if first_pen:
                        line += f" *(Penalty: {first_pen})*"
                    extra_lines.append(line)
                header = (
                    "**Additional Applicable Laws (Cross-Category):**"
                    if cross_category_note
                    else "**Also Covered in Your Question:**"
                )
                blocks.append(header + "\n" + "\n".join(extra_lines))
            elif secondary_hits:
                related = [
                    f"**{h.metadata.get('act')} ({h.metadata.get('section')})**"
                    for h in secondary_hits
                ]
                label = (
                    "**Additional Applicable Laws (Cross-Category):**"
                    if cross_category_note
                    else "**Related Provisions Retrieved:**"
                )
                blocks.append(f"{label} {', '.join(related)}")

        crosswalk = _legacy_crosswalk_note(query)
        if crosswalk:
            blocks.append(crosswalk)

        return "\n\n".join(blocks), "deterministic_rag"
