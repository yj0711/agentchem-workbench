"""Deterministic hashing embedder (offline default).

A hashing vectorizer over token n-grams, L2-normalized. It is NOT semantic like
a transformer, but it is deterministic, dependency-free, and good enough to make
lexical retrieval, ranking, and the full RAG/agent pipeline demonstrable and
reproducible in CI without downloading models or calling an API.
"""
from __future__ import annotations

import hashlib
import re

import numpy as np

from agentchem.embeddings.base import Embedder


class HashingEmbedder(Embedder):
    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def _tokens(self, text: str) -> list[str]:
        words = re.findall(r"[a-z0-9]+", text.lower())
        grams = words + [f"{a}_{b}" for a, b in zip(words, words[1:], strict=False)]
        return grams

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            for tok in self._tokens(text):
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)  # noqa: S324
                idx = h % self.dim
                sign = 1.0 if (h >> 8) & 1 else -1.0
                out[i, idx] += sign
            norm = np.linalg.norm(out[i])
            if norm > 0:
                out[i] /= norm
        return out
