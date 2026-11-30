"""Summarizes the knowledge base or a specific document via RAG + LLM."""
from __future__ import annotations

from agentchem.agents.base import Agent, AgentContext, AgentResult
from agentchem.llm import ChatMessage

_KEYWORDS = ("summar", "overview", "tl;dr", "key points", "digest")


class SummarizerAgent(Agent):
    name = "document_summarizer"
    description = "Produces a grounded summary of retrieved documents."

    def can_handle(self, query: str) -> float:
        return 0.85 if any(k in query.lower() for k in _KEYWORDS) else 0.1

    def run(self, query: str, ctx: AgentContext) -> AgentResult:
        retrieved, step = self._timed("retrieve", lambda: ctx.rag.retrieve(query, k=5))  # type: ignore[attr-defined]
        if not retrieved:
            return AgentResult(agent=self.name, output="Knowledge base is empty.", confidence=0.0)
        context = "\n\n".join(r.chunk.text for r in retrieved)
        prompt = f"CONTEXT:\n{context}\n\nQUESTION: Summarize the key points.\n\nANSWER:"
        result = ctx.llm.complete(  # type: ignore[attr-defined]
            [ChatMessage("system", "Summarize only from context."), ChatMessage("user", prompt)]
        )
        cites = [r.citation() for r in retrieved]
        return AgentResult(agent=self.name, output=result.text, citations=cites,
                           confidence=0.7, steps=[step], data={"tokens": result.tokens})
