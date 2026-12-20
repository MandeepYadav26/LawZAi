"""Vector store backed by FAISS with NumPy cosine-similarity fallback."""

from .store import SearchHit, VectorStore

__all__ = ["SearchHit", "VectorStore"]
