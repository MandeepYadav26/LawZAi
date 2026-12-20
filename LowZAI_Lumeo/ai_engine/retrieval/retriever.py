"""Hybrid semantic + keyword legal retrieval for LowZAI."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from ai_engine.embeddings.embedder import BaseEmbedder
from ai_engine.vector_store.store import SearchHit, VectorStore

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
        "for", "from", "get", "had", "has", "have", "how", "i", "if", "in", "is",
        "it", "its", "me", "my", "no", "not", "of", "on", "or", "our", "pe",
        "should", "tell", "that", "the", "their", "them", "there", "these",
        "they", "this", "to", "under", "was", "we", "what", "when", "where",
        "which", "who", "why", "will", "with", "you", "your", "hai", "kya",
        "kitna", "ka", "ke", "ki", "ko", "mein", "par", "se",
    }
)


@dataclass
class RetrievalResult:
    """Retrieved legal chunk with combined relevance score."""

    chunk_id: str
    text: str
    metadata: dict[str, Any]
    semantic_score: float
    keyword_score: float
    combined_score: float


class HybridLegalRetriever:
    """Retrieves grounded legal chunks with metadata filtering and relevance thresholding."""

    def __init__(
        self,
        embedder: BaseEmbedder,
        vector_store: VectorStore,
        min_score_threshold: float = 0.18,
    ) -> None:
        self.embedder = embedder
        self.vector_store = vector_store
        self.min_score_threshold = min_score_threshold

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        module_filter: str | None = None,
        category_slug: str | None = None,
        vehicle_type: str | None = None,
        jurisdiction: str | None = None,
    ) -> list[RetrievalResult]:
        if not self.vector_store.chunks:
            return []

        q_vec = self.embedder.embed_query(query)
        candidates: list[SearchHit] = self.vector_store.search(
            q_vec,
            top_k=max(top_k * 4, len(self.vector_store.chunks)),
        )
        raw_tokens = set(_TOKEN_RE.findall(query.lower()))
        query_tokens = raw_tokens - _STOPWORDS
        if not query_tokens:
            query_tokens = raw_tokens

        results: list[RetrievalResult] = []
        for hit in candidates:
            meta = hit.metadata
            if module_filter and module_filter != "general" and meta.get("module") != module_filter:
                continue
            if category_slug and meta.get("category_slug") != category_slug:
                continue
            if vehicle_type and meta.get("vehicle_type") not in ("All", vehicle_type, "Four-Wheeler & Two-Wheeler"):
                continue
            if jurisdiction and jurisdiction != "India":
                # Keep central India laws when state-specific record doesn't override,
                # so citizens always see the central statutory baseline too.
                if meta.get("jurisdiction") not in ("India", jurisdiction):
                    continue

            raw_keywords = [str(kw).lower().strip() for kw in (meta.get("keywords") or []) if str(kw).strip()]
            query_lower = query.lower()
            phrase_hits = sum(
                1
                for kw in raw_keywords
                if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", query_lower)
            )
            kw_tokens = set(_TOKEN_RE.findall(" ".join(raw_keywords))) - _STOPWORDS
            doc_tokens = (set(_TOKEN_RE.findall(hit.text.lower())) - _STOPWORDS) | kw_tokens
            overlap = len(query_tokens & doc_tokens)
            keyword_score = overlap / max(len(query_tokens), 1)
            kw_bonus = 0.18 if phrase_hits > 0 else 0.0
            combined = 0.65 * hit.score + 0.35 * keyword_score + kw_bonus

            if phrase_hits == 0 and (hit.score < 0.12 or overlap < 2):
                continue
            if combined < self.min_score_threshold:
                continue

            results.append(
                RetrievalResult(
                    chunk_id=hit.chunk_id,
                    text=hit.text,
                    metadata=meta,
                    semantic_score=hit.score,
                    keyword_score=keyword_score,
                    combined_score=combined,
                )
            )

        # Deduplicate by legal record id so multiple chunks of same provision don't crowd top_k
        deduped: list[RetrievalResult] = []
        seen_ids: set[str] = set()
        for item in sorted(results, key=lambda r: r.combined_score, reverse=True):
            record_id = str(item.metadata.get("id", item.chunk_id))
            if record_id in seen_ids:
                continue
            seen_ids.add(record_id)
            deduped.append(item)
            if len(deduped) >= top_k:
                break
        return deduped
