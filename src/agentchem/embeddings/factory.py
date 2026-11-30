"""Embedder factory."""
from __future__ import annotations

from agentchem.core.config import settings
from agentchem.embeddings.base import Embedder


def get_embedder(provider: str | None = None) -> Embedder:
    name = provider or settings.embed_provider
    if name == "mock":
        from agentchem.embeddings.hashing import HashingEmbedder

        return HashingEmbedder(dim=settings.embed_dim)
    if name == "openai":
        from agentchem.embeddings.openai_embedder import OpenAIEmbedder

        return OpenAIEmbedder()
    raise ValueError(f"unknown embed provider: {name}")
