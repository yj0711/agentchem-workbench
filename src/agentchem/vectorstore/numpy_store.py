"""In-memory NumPy cosine-similarity store (zero-dependency default).

Vectors are assumed L2-normalized, so a dot product is cosine similarity.
Exact search; ideal for portfolio-scale corpora and fully deterministic tests.
"""
from __future__ import annotations

import numpy as np

from agentchem.vectorstore.base import VectorStore


class NumpyVectorStore(VectorStore):
    def __init__(self) -> None:
        self._ids: list[str] = []
        self._matrix: np.ndarray | None = None

    def add(self, ids: list[str], vectors: np.ndarray) -> None:
        self._ids.extend(ids)
        self._matrix = vectors if self._matrix is None else np.vstack([self._matrix, vectors])

    def search(self, vector: np.ndarray, k: int) -> list[tuple[str, float]]:
        if self._matrix is None or not self._ids:
            return []
        sims = self._matrix @ vector.reshape(-1)
        k = min(k, len(self._ids))
        top = np.argsort(-sims)[:k]
        return [(self._ids[i], float(sims[i])) for i in top]

    def size(self) -> int:
        return len(self._ids)
