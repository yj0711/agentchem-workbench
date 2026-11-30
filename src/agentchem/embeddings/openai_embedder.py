"""OpenAI-compatible embeddings."""
from __future__ import annotations

import httpx
import numpy as np

from agentchem.core.config import settings
from agentchem.embeddings.base import Embedder


class OpenAIEmbedder(Embedder):
    def __init__(self, model: str = "text-embedding-3-small", dim: int = 1536) -> None:
        self.model = model
        self.dim = dim

    def embed(self, texts: list[str]) -> np.ndarray:
        resp = httpx.post(
            f"{settings.llm_base_url.rstrip('/')}/embeddings",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={"model": self.model, "input": texts},
            timeout=60,
        )
        resp.raise_for_status()
        vecs = [d["embedding"] for d in resp.json()["data"]]
        arr = np.array(vecs, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        return arr / np.clip(norms, 1e-9, None)
