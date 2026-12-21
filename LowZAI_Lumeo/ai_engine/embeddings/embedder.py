"""Vector embedding generators (Sentence Transformers primary, pure-NumPy TF-IDF fallback)."""

from __future__ import annotations

import math
import pickle
from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from ai_engine.text_processing.processor import extract_statute_refs, tokenize_legal


class BaseEmbedder(ABC):
    """Abstract interface for dense text embedding providers."""

    backend_name: str = "base"

    @abstractmethod
    def fit(self, texts: Sequence[str]) -> None:
        """Fit vectorizer state if required by the backend."""

    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        """Return an L2-normalized float32 matrix of shape (n_docs, dim)."""

    @abstractmethod
    def embed_query(self, query: str) -> np.ndarray:
        """Return an L2-normalized float32 vector of shape (dim,)."""


class TfidfEmbedder(BaseEmbedder):
    """Lightweight deterministic L2-normalized TF-IDF embedder.

    Uses stopword-filtered, stemmed legal unigrams + bigrams plus canonical
    statutory tokens (e.g. rule_100, 194d, 138) so morphological variants and
    section-targeted queries match reliably with zero heavy ML dependencies.
    """

    backend_name = "tfidf"

    def __init__(self, max_features: int = 6144) -> None:
        self.max_features = max_features
        self.vocab: dict[str, int] = {}
        self.idf: np.ndarray = np.empty(0, dtype=np.float32)
        self._is_fitted = False

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        tokens = tokenize_legal(text, stem=True, drop_stopwords=True)
        bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
        statute_tokens = [f"__stat_{ref}" for ref in extract_statute_refs(text)]
        return tokens + bigrams + statute_tokens

    def get_vocabulary_terms(self) -> list[str]:
        """Return raw unigram terms learned during fit (used for typo tolerance)."""
        return [
            term
            for term in self.vocab
            if " " not in term and not term.startswith("__stat_")
        ]

    def fit(self, texts: Sequence[str]) -> None:
        if not texts:
            raise ValueError("Cannot fit TfidfEmbedder on empty text collection.")

        n_docs = len(texts)
        df_counts: Counter[str] = Counter()
        for text in texts:
            df_counts.update(set(self._tokenize(text)))

        most_common = df_counts.most_common(self.max_features)
        self.vocab = {term: idx for idx, (term, _) in enumerate(most_common)}
        self.idf = np.array(
            [math.log((1.0 + n_docs) / (1.0 + df)) + 1.0 for _, df in most_common],
            dtype=np.float32,
        )
        self._is_fitted = True

    def _vectorize(self, text: str) -> np.ndarray:
        vec = np.zeros(len(self.vocab), dtype=np.float32)
        counts = Counter(self._tokenize(text))
        for term, tf in counts.items():
            idx = self.vocab.get(term)
            if idx is None:
                continue
            weight = (1.0 + math.log(tf)) * self.idf[idx]
            if term.startswith("__stat_"):
                weight *= 1.35
            vec[idx] = weight
        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        if not self._is_fitted:
            self.fit(texts)
        if not self.vocab:
            return np.zeros((len(texts), 1), dtype=np.float32)
        return np.vstack([self._vectorize(t) for t in texts]).astype(np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        if not self._is_fitted:
            raise RuntimeError("TfidfEmbedder must be fitted before embedding queries.")
        if not self.vocab:
            return np.zeros(1, dtype=np.float32)
        return self._vectorize(query)

    def save(self, path: str | Path) -> None:
        Path(path).write_bytes(pickle.dumps({"vocab": self.vocab, "idf": self.idf}))

    def load(self, path: str | Path) -> None:
        state = pickle.loads(Path(path).read_bytes())
        self.vocab = state["vocab"]
        self.idf = state["idf"]
        self._is_fitted = True


class SentenceTransformerEmbedder(BaseEmbedder):
    """Dense neural embedder backed by sentence-transformers."""

    backend_name = "sentence_transformers"

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def fit(self, texts: Sequence[str]) -> None:
        return None

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        vectors = self.model.encode(
            list(texts),
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        vector = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return np.asarray(vector[0], dtype=np.float32)


def create_embedder(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    prefer_transformer: bool = False,
) -> BaseEmbedder:
    """Create a SentenceTransformerEmbedder when requested & available, else TfidfEmbedder."""
    if prefer_transformer:
        try:
            return SentenceTransformerEmbedder(model_name=model_name)
        except Exception:
            pass
    return TfidfEmbedder()
