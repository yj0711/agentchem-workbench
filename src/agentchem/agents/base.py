"""Agent abstraction for a small, typed, custom orchestration framework.

Deliberately not LangGraph: a compact protocol we fully own reads better in
review ('built it, not glued it') and avoids framework churn. Each agent
declares whether it ``can_handle`` an intent and returns a structured result
plus timeline steps for observability.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from agentchem.core.models import AgentStep, Citation


@dataclass
class AgentContext:
    """Shared services injected into every agent (dependency injection)."""

    rag: object
    analytics: object
    chem: object
    llm: object
    repo: object
    payload: dict[str, object] = field(default_factory=dict)


@dataclass
class AgentResult:
    agent: str
    output: str
    citations: list[Citation] = field(default_factory=list)
    confidence: float = 0.0
    steps: list[AgentStep] = field(default_factory=list)
    data: dict[str, object] = field(default_factory=dict)


class Agent(ABC):
    name: str = "agent"
    description: str = ""

    @abstractmethod
    def can_handle(self, query: str) -> float:
        """Return a 0..1 confidence that this agent should handle the query."""
        raise NotImplementedError

    @abstractmethod
    def run(self, query: str, ctx: AgentContext) -> AgentResult:
        raise NotImplementedError

    def _timed(self, action: str, fn):  # type: ignore[no-untyped-def]
        start = time.perf_counter()
        value = fn()
        step = AgentStep(agent=self.name, action=action,
                         latency_ms=round((time.perf_counter() - start) * 1000, 2))
        return value, step
