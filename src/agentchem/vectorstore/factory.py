"""Vector store factory."""
from __future__ import annotations

from agentchem.core.config import settings
from agentchem.vectorstore.base import VectorStore


def get_vector_store(backend: str | None = None, dim: int | None = None) -> VectorStore:
    name = backend or settings.vector_backend
    if name == "numpy":
        from agentchem.vectorstore.numpy_store import NumpyVectorStore

        return NumpyVectorStore()
    if name == "faiss":
        from agentchem.vectorstore.faiss_store import FaissVectorStore

        return FaissVectorStore(dim=dim or settings.embed_dim)
    raise ValueError(f"unknown vector backend: {name}")
