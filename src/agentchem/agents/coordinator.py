"""Coordinator: routes a query to the best specialized agent.

Routing is a transparent, testable scoring function over the registered agents'
``can_handle`` signals (plus payload hints). Optionally an LLM tie-breaker can
refine ambiguous routes, but the default is deterministic so behavior is
explainable -- important for a research setting.
"""
from __future__ import annotations

from agentchem.agents.base import Agent, AgentContext


class Coordinator:
    def __init__(self, agents: list[Agent]) -> None:
        self.agents = agents

    def route(self, query: str, ctx: AgentContext) -> Agent:
        scores = [(a, self._score(a, query, ctx)) for a in self.agents]
        scores.sort(key=lambda t: t[1], reverse=True)
        return scores[0][0]

    def ranked(self, query: str, ctx: AgentContext) -> list[tuple[str, float]]:
        return sorted(
            ((a.name, round(self._score(a, query, ctx), 3)) for a in self.agents),
            key=lambda t: t[1], reverse=True,
        )

    @staticmethod
    def _score(agent: Agent, query: str, ctx: AgentContext) -> float:
        score = agent.can_handle(query)
        # Payload hints boost the obviously-correct agent.
        if agent.name == "csv_analytics" and isinstance(ctx.payload.get("csv_bytes"), bytes):
            score += 0.5
        if agent.name == "molecular_analysis" and ctx.payload.get("smiles"):
            score += 0.5
        return score
