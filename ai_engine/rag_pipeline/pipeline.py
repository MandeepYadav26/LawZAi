"""Complete Retrieval-Augmented Generation pipeline for LowZAI."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ai_engine.classification.classifier import LegalQueryClassifier, QueryClassification
from ai_engine.document_loader.loader import LegalDocument, load_json_dataset
from ai_engine.embeddings.embedder import BaseEmbedder, create_embedder
from ai_engine.prompts.templates import LEGAL_DISCLAIMER, build_rag_prompt
from ai_engine.retrieval.retriever import HybridLegalRetriever, RetrievalResult
from ai_engine.text_processing.processor import chunk_legal_document, normalize_hinglish_query
from ai_engine.vector_store.store import VectorStore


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
    last_verified: str | None = None
    disclaimer: str = LEGAL_DISCLAIMER
    citations: list[dict[str, Any]] = field(default_factory=list)
    engine_mode: str = "deterministic_rag"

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
            "last_verified": self.last_verified,
            "disclaimer": self.disclaimer,
            "citations": self.citations,
            "engine_mode": self.engine_mode,
        }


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
        self.gemini_api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "")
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

    def answer(
        self,
        query: str,
        top_k: int = 3,
        jurisdiction_override: str | None = None,
        module_override: str | None = None,
        category_override: str | None = None,
        vehicle_type_override: str | None = None,
    ) -> RAGResponse:
        """Run query understanding, classification, retrieval, and grounded synthesis."""
        normalized = normalize_hinglish_query(query)
        classification: QueryClassification = self.classifier.classify(normalized)

        target_jurisdiction = jurisdiction_override or classification.jurisdiction
        target_module = module_override or (
            classification.module if classification.module != "general" else None
        )

        assert self.retriever is not None
        hits = self.retriever.retrieve(
            normalized,
            top_k=top_k,
            module_filter=target_module,
            category_slug=category_override,
            vehicle_type=vehicle_type_override,
            jurisdiction=target_jurisdiction,
        )

        # Fallback: relax strict module/category filter if targeted search returned nothing
        if not hits and (target_module or category_override or vehicle_type_override):
            hits = self.retriever.retrieve(
                normalized,
                top_k=top_k,
                jurisdiction=target_jurisdiction,
            )

        if not hits:
            return self._build_ungrounded_response(query, normalized, classification, target_jurisdiction)

        return self._build_grounded_response(query, normalized, classification, target_jurisdiction, hits)

    def _build_ungrounded_response(
        self,
        query: str,
        normalized: str,
        classification: QueryClassification,
        jurisdiction: str,
    ) -> RAGResponse:
        return RAGResponse(
            query=query,
            normalized_query=normalized,
            module=classification.module,
            category=classification.category,
            jurisdiction=jurisdiction,
            grounded=False,
            answer_summary=(
                "I could not find a verified statutory record matching your question in the "
                "current LowZAI knowledge base. To avoid giving inaccurate legal penalties or "
                "sections, I have not generated an unverified answer. Please verify directly "
                "on India Code (indiacode.nic.in) or MoRTH (morth.nic.in), or rephrase with "
                "more specific details."
            ),
            official_sources=[
                {"source": "India Code (Central Acts)", "url": "https://www.indiacode.nic.in/"},
                {"source": "Ministry of Road Transport & Highways", "url": "https://morth.nic.in/"},
            ],
            engine_mode="uncertainty_fallback",
        )

    def _build_grounded_response(
        self,
        query: str,
        normalized: str,
        classification: QueryClassification,
        jurisdiction: str,
        hits: list[RetrievalResult],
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
        summary_text, engine_mode = self._generate_answer_text(query, normalized, hits, primary)

        detected_module = str(primary.get("module") or classification.module)
        detected_category = str(primary.get("category") or classification.category)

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
            last_verified=max(verified_dates) if verified_dates else None,
            citations=citations,
            engine_mode=engine_mode,
        )

    def _generate_answer_text(
        self,
        query: str,
        normalized: str,
        hits: list[RetrievalResult],
        primary: dict[str, Any],
    ) -> tuple[str, str]:
        if self.gemini_api_key and not self.gemini_api_key.startswith("replace-"):
            prompt = build_rag_prompt(query, normalized, hits)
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
                    resp = model.generate_content(prompt)
                    if getattr(resp, "text", None):
                        return str(resp.text).strip(), "gemini_legacy_rag"
                except Exception:
                    pass

        # Deterministic strictly-grounded synthesis directly from retrieved records
        lines = [str(primary.get("summary") or primary.get("legal_text"))]
        penalties = primary.get("penalties") or {}
        if penalties.get("first_offense"):
            lines.append(f"Applicable penalty: {penalties['first_offense']}.")
        if primary.get("judgments"):
            lines.append(f"Relevant judgment: {'; '.join(primary['judgments'])}.")
        if primary.get("exceptions"):
            lines.append(f"Exceptions: {primary['exceptions']}")
        if primary.get("state_specific_rules"):
            lines.append(f"State/applicability note: {primary['state_specific_rules']}")
        return " ".join(lines), "deterministic_rag"
