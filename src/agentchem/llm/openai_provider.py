"""OpenAI-compatible provider (works with OpenAI, vLLM, Ollama, LiteLLM, etc.)."""
from __future__ import annotations

import httpx

from agentchem.core.config import settings
from agentchem.llm.base import ChatMessage, LLMProvider, LLMResult


class OpenAICompatibleLLM(LLMProvider):
    def __init__(self, base_url: str | None = None, model: str | None = None,
                 api_key: str | None = None) -> None:
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.model = model or settings.llm_model
        self.api_key = api_key or settings.llm_api_key

    def complete(self, messages: list[ChatMessage], *, temperature: float = 0.1) -> LLMResult:
        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "temperature": temperature,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        tokens = int(data.get("usage", {}).get("total_tokens", 0))
        return LLMResult(text=text, tokens=tokens)
