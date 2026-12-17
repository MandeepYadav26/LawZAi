"""Vector storage and similarity search for LowZAI legal chunks."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass
class SearchHit:
    """Single vector retrieval hit with similarity score and chunk metadata."""

    chunk_id: str
    text: str
    metadata: dict[str, Any]
    score: float


class VectorStore:
    """Unified FAISS IndexFlatIP store with pure-NumPy inner-product fallback."""

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.chunks: list[dict[str, Any]] = []
        self._vectors: np.ndarray | None = None
        self._faiss_index = None
        self.backend_name = self._init_backend(dimension)

    def _init_backend(self, dimension: int) -> str:
        try:
            import faiss

            self._faiss_index = faiss.IndexFlatIP(dimension)
            return "faiss"
        except ImportError:
            self._faiss_index = None
            return "numpy_cosine"

    def add(self, embeddings: np.ndarray, chunks: list[dict[str, Any]]) -> None:
        """Add normalized float32 embeddings and matching chunk records."""
        if len(embeddings) != len(chunks):
            raise ValueError("Number of embeddings must match number of chunks.")
        if len(chunks) == 0:
            return

        vecs = np.asarray(embeddings, dtype=np.float32)
        if vecs.ndim != 2 or vecs.shape[1] != self.dimension:
            raise ValueError(
                f"Expected embeddings shape (N, {self.dimension}), got {vecs.shape}"
            )

        self.chunks.extend(chunks)
        if self._faiss_index is not None:
            self._faiss_index.add(vecs)
        else:
            self._vectors = (
                vecs if self._vectors is None else np.vstack([self._vectors, vecs])
            )

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> list[SearchHit]:
        """Return top-k chunks ranked by cosine / inner-product similarity."""
        if not self.chunks:
            return []

        q = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
        k = min(top_k, len(self.chunks))

        if self._faiss_index is not None:
            scores, indices = self._faiss_index.search(q, k)
            ranked = zip(scores[0].tolist(), indices[0].tolist(), strict=True)
        else:
            assert self._vectors is not None
            sims = (self._vectors @ q.T).ravel()
            top_indices = np.argsort(-sims)[:k]
            ranked = ((float(sims[idx]), int(idx)) for idx in top_indices)

        hits: list[SearchHit] = []
        for score, idx in ranked:
            if idx < 0 or idx >= len(self.chunks):
                continue
            chunk = self.chunks[idx]
            hits.append(
                SearchHit(
                    chunk_id=str(chunk["chunk_id"]),
                    text=str(chunk["text"]),
                    metadata=dict(chunk["metadata"]),
                    score=float(score),
                )
            )
        return hits

    def save(self, directory: str | Path) -> None:
        """Persist vector store metadata and index to disk."""
        target = Path(directory)
        target.mkdir(parents=True, exist_ok=True)
        (target / "chunks.json").write_text(
            json.dumps(self.chunks, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (target / "config.json").write_text(
            json.dumps({"dimension": self.dimension, "backend": self.backend_name}),
            encoding="utf-8",
        )
        if self._faiss_index is not None:
            import faiss

            faiss.write_index(self._faiss_index, str(target / "lowzai.index"))
        elif self._vectors is not None:
            np.save(target / "vectors.npy", self._vectors)

    @classmethod
    def load(cls, directory: str | Path) -> VectorStore:
        """Load a persisted vector store from disk."""
        target = Path(directory)
        config = json.loads((target / "config.json").read_text(encoding="utf-8"))
        store = cls(dimension=int(config["dimension"]))
        store.chunks = json.loads((target / "chunks.json").read_text(encoding="utf-8"))

        index_file = target / "lowzai.index"
        npy_file = target / "vectors.npy"
        if store._faiss_index is not None and index_file.exists():
            import faiss

            store._faiss_index = faiss.read_index(str(index_file))
        elif npy_file.exists():
            store._vectors = np.load(npy_file)
            if store._faiss_index is not None:
                store._faiss_index.add(store._vectors.astype(np.float32))
        return store
