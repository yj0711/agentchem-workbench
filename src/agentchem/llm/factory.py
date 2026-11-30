"""LLM provider factory."""
from __future__ import annotations

from agentchem.core.config import settings
from agentchem.llm.base import LLMProvider


def get_llm(provider: str | None = None) -> LLMProvider:
    name = provider or settings.llm_provider
    if name == "mock":
        from agentchem.llm.mock import MockLLM

        return MockLLM()
    if name == "openai":
        from agentchem.llm.openai_provider import OpenAICompatibleLLM

        return OpenAICompatibleLLM()
    raise ValueError(f"unknown llm provider: {name}")
