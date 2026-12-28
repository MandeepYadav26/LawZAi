"""Hybrid semantic + BM25 + statute-aware legal retrieval for LowZAI."""

from __future__ import annotations

import difflib
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from ai_engine.embeddings.embedder import BaseEmbedder
from ai_engine.text_processing.processor import (
    LEGAL_STOPWORDS,
    extract_statute_refs,
    normalize_typos,
    stem_token,
    tokenize_legal,
)
from ai_engine.vector_store.store import SearchHit, VectorStore

_ALPHA_RE = re.compile(r"[a-z]{5,}")


@dataclass
class RetrievalResult:
    """Retrieved legal chunk with detailed hybrid relevance scores."""

    chunk_id: str
    text: str
    metadata: dict[str, Any]
    semantic_score: float
    keyword_score: float
    combined_score: float
    bm25_score: float = 0.0
    statute_match: bool = False
    matched_terms: list[str] = field(default_factory=list)


@dataclass
class _ChunkIndexEntry:
    """Precomputed lightweight lexical + statutory index entry for one chunk."""

    tf: Counter[str]
    doc_len: int
    field_high: set[str]
    field_body: set[str]
    raw_keywords: list[str]
    keyword_patterns: list[re.Pattern[str]]
    statute_primary: set[str]
    statute_secondary: set[str]


class HybridLegalRetriever:
    """Retrieves grounded legal chunks with BM25, vector similarity, statute boost, and typo tolerance."""

    def __init__(
        self,
        embedder: BaseEmbedder,
        vector_store: VectorStore,
        min_score_threshold: float = 0.20,
        bm25_k1: float = 1.5,
        bm25_b: float = 0.75,
        min_relative_ratio: float = 0.45,
    ) -> None:
        self.embedder = embedder
        self.vector_store = vector_store
        self.min_score_threshold = min_score_threshold
        self.bm25_k1 = bm25_k1
        self.bm25_b = bm25_b
        self.min_relative_ratio = min_relative_ratio

        self._entries: dict[str, _ChunkIndexEntry] = {}
        self._doc_freqs: Counter[str] = Counter()
        self._avg_doc_len: float = 1.0
        self._raw_vocab: list[str] = []
        self._build_lexical_index()

    def _build_lexical_index(self) -> None:
        """Precompute BM25 statistics, field token sets, and statutory reference sets."""
        chunks = self.vector_store.chunks
        if not chunks:
            return

        total_len = 0
        raw_vocab_set: set[str] = set()
        for chunk in chunks:
            cid = str(chunk.get("chunk_id", ""))
            text = str(chunk.get("text", ""))
            meta = chunk.get("metadata") or {}

            high_text = " ".join(
                [
                    str(meta.get("topic", "")),
                    str(meta.get("act", "")),
                    str(meta.get("section", "")),
                    str(meta.get("category", "")),
                    " ".join(str(kw) for kw in (meta.get("keywords") or [])),
                ]
            )
            tokens_high = tokenize_legal(high_text, stem=True, drop_stopwords=True)
            tokens_body = tokenize_legal(text, stem=True, drop_stopwords=True)
            # Weight high-signal metadata fields higher in BM25 TF without bloating body len
            all_tokens = tokens_body + tokens_high
            tf = Counter(all_tokens)
            doc_len = max(len(all_tokens), 1)
            total_len += doc_len

            for term in tf:
                self._doc_freqs[term] += 1

            raw_vocab_set.update(_ALPHA_RE.findall(f"{high_text} {text}".lower()))

            primary_ref_text = " ".join(
                [str(meta.get("act", "")), str(meta.get("section", ""))]
                + [str(sub) for sub in (meta.get("subsections") or [])]
            )
            secondary_ref_text = " ".join(
                [
                    str(meta.get("act", "")),
                    " ".join(str(kw) for kw in (meta.get("keywords") or [])),
                    str(meta.get("summary", "")),
                ]
            )
            raw_keywords = [
                str(kw).lower().strip()
                for kw in (meta.get("keywords") or [])
                if str(kw).strip()
            ]
            keyword_patterns = [
                re.compile(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])")
                for kw in raw_keywords
            ]

            self._entries[cid] = _ChunkIndexEntry(
                tf=tf,
                doc_len=doc_len,
                field_high=set(tokens_high),
                field_body=set(tokens_body),
                raw_keywords=raw_keywords,
                keyword_patterns=keyword_patterns,
                statute_primary=set(extract_statute_refs(primary_ref_text)),
                statute_secondary=set(extract_statute_refs(secondary_ref_text)),
            )

        self._avg_doc_len = total_len / max(len(chunks), 1)
        self._raw_vocab = sorted(raw_vocab_set - LEGAL_STOPWORDS)

    def _bm25_raw(self, entry: _ChunkIndexEntry, query_tokens: set[str], n_docs: int) -> float:
        score = 0.0
        dl_norm = 1.0 - self.bm25_b + self.bm25_b * (entry.doc_len / max(self._avg_doc_len, 1.0))
        for term in query_tokens:
            tf = entry.tf.get(term, 0)
            if tf == 0:
                continue
            df = self._doc_freqs.get(term, 0)
            idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
            denom = tf + self.bm25_k1 * dl_norm
            score += idf * (tf * (self.bm25_k1 + 1.0)) / max(denom, 1e-6)
        return score

    @staticmethod
    def _match_statutes(
        query_statutes: set[str],
        doc_primary: set[str],
        doc_secondary: set[str],
    ) -> tuple[bool, bool]:
        """Match statutory references while blocking conflicting Act families for the same number."""
        if not query_statutes:
            return False, False

        q_qualified: dict[str, set[str]] = {}
        q_bare: set[str] = set()
        for ref in query_statutes:
            if "_" in ref:
                fam, num = ref.split("_", 1)
                q_qualified.setdefault(num, set()).add(fam)
            else:
                q_bare.add(ref)

        def _families_by_num(refs: set[str]) -> dict[str, set[str]]:
            mapping: dict[str, set[str]] = {}
            for r in refs:
                if "_" in r:
                    fam, num = r.split("_", 1)
                    mapping.setdefault(num, set()).add(fam)
            return mapping

        def _matches(doc_refs: set[str]) -> bool:
            if not doc_refs:
                return False
            d_fams = _families_by_num(doc_refs)
            # 1) Exact qualified match always counts
            for num, q_fams in q_qualified.items():
                if num in d_fams and (q_fams & d_fams[num]):
                    return True
            # 2) Bare number match counts only if query didn't restrict that number to a different Act
            for ref in q_bare:
                if ref not in doc_refs:
                    continue
                if ref in q_qualified and ref in d_fams and not (q_qualified[ref] & d_fams[ref]):
                    # Conflicting Act family (e.g., query asked BNS 106, doc is TPA 106)
                    continue
                return True
            return False

        return _matches(doc_primary), _matches(doc_secondary)

    def _expand_fuzzy_tokens(self, query: str, existing_stemmed: set[str]) -> set[str]:
        """Recover likely misspelled domain terms (>=5 chars) not already in corpus."""
        if not self._raw_vocab:
            return set()
        raw_words = re.findall(r"\b[a-z]{5,}\b", normalize_typos(query.lower()))
        recovered: set[str] = set()
        for word in raw_words:
            if word in LEGAL_STOPWORDS:
                continue
            stem = stem_token(word)
            if stem in self._doc_freqs or stem in existing_stemmed:
                continue
            matches = difflib.get_close_matches(word, self._raw_vocab, n=1, cutoff=0.84)
            if matches:
                recovered.add(stem_token(matches[0]))
        return recovered

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        module_filter: str | None = None,
        category_slug: str | None = None,
        vehicle_type: str | None = None,
        jurisdiction: str | None = None,
        allow_single_word: bool = False,
    ) -> list[RetrievalResult]:
        if not self.vector_store.chunks:
            return []

        n_docs = len(self.vector_store.chunks)
        query_lower = normalize_typos(query.lower())
        query_statutes = set(extract_statute_refs(query_lower))
        raw_query_part = query_lower.split("|", 1)[0].strip()
        raw_tokens = tokenize_legal(raw_query_part, stem=True, drop_stopwords=True)
        expanded_tokens = tokenize_legal(query_lower, stem=True, drop_stopwords=True)

        # Defer bare single-word broad queries (e.g. "police", "property", "car")
        # to the dynamic topic suggestion analyzer unless a statute code is cited
        # OR Devanagari/Hinglish expansion yielded multiple canonical legal tokens.
        has_devanagari_expansion = bool(re.search(r"[\u0900-\u097f]", raw_query_part)) and len(expanded_tokens) >= 2
        if not allow_single_word and len(set(raw_tokens)) <= 1 and not query_statutes and not has_devanagari_expansion:
            return []

        query_tokens = set(expanded_tokens) if expanded_tokens else set(raw_tokens)
        fuzzy_tokens = self._expand_fuzzy_tokens(raw_query_part, query_tokens)
        effective_query_tokens = query_tokens | fuzzy_tokens
        if not effective_query_tokens:
            return []

        # Re-query embedder with fuzzy-recovered stems if any typo was fixed dynamically
        embed_query = f"{query} {' '.join(sorted(fuzzy_tokens))}" if fuzzy_tokens else query
        q_vec = self.embedder.embed_query(embed_query)
        candidates: list[SearchHit] = self.vector_store.search(
            q_vec,
            top_k=max(top_k * 5, n_docs),
        )

        # First pass: filter & collect raw BM25 scores for clean [0, 1] normalization
        filtered: list[tuple[SearchHit, _ChunkIndexEntry, float]] = []
        max_bm25 = 0.0
        for hit in candidates:
            meta = hit.metadata
            if module_filter and module_filter != "general" and meta.get("module") != module_filter:
                continue
            if category_slug and meta.get("category_slug") != category_slug:
                continue
            if vehicle_type and meta.get("vehicle_type") not in ("All", vehicle_type, "Four-Wheeler & Two-Wheeler"):
                continue
            if jurisdiction and jurisdiction != "India":
                if meta.get("jurisdiction") not in ("India", jurisdiction):
                    continue

            entry = self._entries.get(hit.chunk_id)
            if entry is None:
                continue
            raw_bm25 = self._bm25_raw(entry, effective_query_tokens, n_docs)
            if raw_bm25 > max_bm25:
                max_bm25 = raw_bm25
            filtered.append((hit, entry, raw_bm25))

        # Reciprocal Rank Fusion (RRF) consensus across Vector rank & BM25 rank
        rrf_k = 60.0
        vec_ranked = sorted(filtered, key=lambda x: x[0].score, reverse=True)
        bm25_ranked = sorted(filtered, key=lambda x: x[2], reverse=True)
        vec_ranks = {item[0].chunk_id: idx for idx, item in enumerate(vec_ranked, start=1)}
        bm25_ranks = {item[0].chunk_id: idx for idx, item in enumerate(bm25_ranked, start=1)}
        max_rrf = 2.0 / (rrf_k + 1.0)

        results: list[RetrievalResult] = []
        norm_denom = max(max_bm25, 1.0)
        for hit, entry, raw_bm25 in filtered:
            meta = hit.metadata

            # Exact multi-word/single-word keyword phrase matching (pre-compiled regexes)
            phrase_hits = sum(1 for pat in entry.keyword_patterns if pat.search(query_lower))

            # Field-weighted token overlap
            matched_high = effective_query_tokens & entry.field_high
            matched_body = (effective_query_tokens & entry.field_body) - matched_high
            all_matched = matched_high | matched_body
            overlap_count = len(all_matched)
            high_coverage = len(matched_high) / max(len(effective_query_tokens), 1)
            total_coverage = overlap_count / max(len(effective_query_tokens), 1)
            keyword_score = min(1.0, 0.65 * total_coverage + 0.35 * high_coverage)

            # Act-qualified statutory matching prevents cross-Act collisions
            # (e.g., BNS Section 106 must NOT boost Transfer of Property Act Section 106).
            statute_primary_hit, statute_secondary_hit = self._match_statutes(
                query_statutes, entry.statute_primary, entry.statute_secondary
            )
            statute_match = statute_primary_hit or statute_secondary_hit

            statute_bonus = 0.36 if statute_primary_hit else (0.18 if statute_secondary_hit else 0.0)
            phrase_bonus = min(0.24, 0.14 * phrase_hits)
            bm25_norm = raw_bm25 / norm_denom
            rrf_raw = (1.0 / (rrf_k + vec_ranks[hit.chunk_id])) + (
                1.0 / (rrf_k + bm25_ranks[hit.chunk_id])
            )
            rrf_norm = rrf_raw / max_rrf

            # Strict anti-hallucination gate: avoid false positives on out-of-scope queries
            if not statute_match and phrase_hits == 0:
                if hit.score < 0.14 or overlap_count < 2:
                    continue

            combined = (
                0.38 * hit.score
                + 0.27 * bm25_norm
                + 0.25 * keyword_score
                + 0.10 * rrf_norm
                + phrase_bonus
                + statute_bonus
            )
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
                    bm25_score=bm25_norm,
                    statute_match=statute_match,
                    matched_terms=sorted(all_matched)[:12],
                )
            )

        # Deduplicate by legal record id & prune weak trailing citations relative to best hit
        sorted_hits = sorted(results, key=lambda r: r.combined_score, reverse=True)
        best_score = sorted_hits[0].combined_score if sorted_hits else 0.0
        rel_floor = best_score * self.min_relative_ratio

        deduped: list[RetrievalResult] = []
        seen_ids: set[str] = set()
        for item in sorted_hits:
            if deduped and item.combined_score < rel_floor:
                break
            record_id = str(item.metadata.get("id", item.chunk_id))
            if record_id in seen_ids:
                continue
            seen_ids.add(record_id)
            deduped.append(item)
            if len(deduped) >= top_k:
                break
        return deduped
