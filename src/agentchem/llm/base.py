"""LLM provider abstraction."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ChatMessage:
    role: str
    content: str


@dataclass
class LLMResult:
    text: str
    tokens: int


class LLMProvider(ABC):
    @abstractmethod
    def complete(self, messages: list[ChatMessage], *, temperature: float = 0.1) -> LLMResult:
        raise NotImplementedError
