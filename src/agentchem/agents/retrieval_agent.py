"""Answers knowledge questions via the RAG pipeline with citations."""
from __future__ import annotations

from agentchem.agents.base import Agent, AgentContext, AgentResult
from agentchem.rag import RAGPipeline


class RetrievalAgent(Agent):
    name = "research_retrieval"
    description = "Retrieves and synthesizes answers from the knowledge base with citations."

    def can_handle(self, query: str) -> float:
        return 0.4  # default fallback handler

    def run(self, query: str, ctx: AgentContext) -> AgentResult:
        rag: RAGPipeline = ctx.rag  # type: ignore[assignment]
        answer, step = self._timed("rag.answer", lambda: rag.answer(query, k=4))
        return AgentResult(
            agent=self.name, output=answer.answer, citations=answer.citations,
            confidence=answer.confidence, steps=[step],
            data={"tokens": answer.tokens_used},
        )
