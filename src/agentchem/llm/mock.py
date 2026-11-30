"""Deterministic offline LLM.

It performs *grounded extractive* answering: given the retrieved context in the
prompt, it stitches a concise answer from that context so the whole pipeline
(routing, retrieval, citation, provenance) is demonstrable with zero API keys
and is fully reproducible in tests.
"""
from __future__ import annotations

import re

from agentchem.llm.base import ChatMessage, LLMProvider, LLMResult


class MockLLM(LLMProvider):
    def complete(self, messages: list[ChatMessage], *, temperature: float = 0.1) -> LLMResult:
        user = next((m.content for m in reversed(messages) if m.role == "user"), "")
        context = _extract_block(user, "CONTEXT")
        question = _extract_block(user, "QUESTION") or user
        answer = self._synthesize(question, context)
        return LLMResult(text=answer, tokens=_estimate_tokens(user + answer))

    @staticmethod
    def _synthesize(question: str, context: str) -> str:
        if not context.strip():
            return "I don't have enough grounded context to answer that."
        # Pick the context sentences most lexically relevant to the question.
        ignored = {"the", "what", "which", "does", "about", "say", "are", "from"}
        q_terms = set(re.findall(r"[a-z0-9_]{3,}", question.lower())) - ignored
        sentences = []
        for block in context.split("\n\n"):
            lines = [line.strip() for line in block.splitlines() if line.strip()]
            if lines and lines[0].startswith("[") and lines[0].endswith("]"):
                lines.pop(0)
            lines = [line for line in lines if not line.startswith("#")]
            sentences.extend(re.split(r"(?<=[.!?])\s+", " ".join(lines)))
        scored = sorted(
            sentences,
            key=lambda s: len(q_terms & set(re.findall(r"[a-z0-9_]+", s.lower()))),
            reverse=True,
        )
        limit = 2 if "summar" in question.lower() else 1
        top = [s.strip() for s in scored if s.strip()][:limit]
        body = " ".join(top) if top else context[:280]
        return f"Based on the retrieved sources: {body}"


def _extract_block(text: str, label: str) -> str:
    m = re.search(rf"{label}:\s*(.*?)(?:\n[A-Z]+:|\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)
