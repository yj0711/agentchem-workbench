"""Vector store abstraction."""
from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class VectorStore(ABC):
    @abstractmethod
    def add(self, ids: list[str], vectors: np.ndarray) -> None: ...

    @abstractmethod
    def search(self, vector: np.ndarray, k: int) -> list[tuple[str, float]]:
        """Return [(id, cosine_similarity)] for the top-k nearest vectors."""
        ...

    @abstractmethod
    def size(self) -> int: ...
