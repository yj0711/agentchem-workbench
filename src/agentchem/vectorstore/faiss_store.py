"""FAISS-backed store (optional 'rag' extra) for larger corpora."""
from __future__ import annotations

import numpy as np

from agentchem.vectorstore.base import VectorStore


class FaissVectorStore(VectorStore):
    def __init__(self, dim: int) -> None:
        import faiss

        self._index = faiss.IndexFlatIP(dim)  # inner product == cosine on normalized vecs
        self._ids: list[str] = []

    def add(self, ids: list[str], vectors: np.ndarray) -> None:
        self._ids.extend(ids)
        self._index.add(vectors.astype("float32"))

    def search(self, vector: np.ndarray, k: int) -> list[tuple[str, float]]:
        if not self._ids:
            return []
        k = min(k, len(self._ids))
        scores, idx = self._index.search(vector.reshape(1, -1).astype("float32"), k)
        return [(self._ids[i], float(scores[0][j])) for j, i in enumerate(idx[0]) if i >= 0]

    def size(self) -> int:
        return len(self._ids)
