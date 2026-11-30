"""Orchestrator wires services into agents and executes a routed workflow.

Produces a fully-populated Answer with the agent route, per-step timeline
(observability), citations, confidence, tokens, and total latency.
"""
from __future__ import annotations

import time

from agentchem.agents.base import AgentContext
from agentchem.agents.coordinator import Coordinator
from agentchem.agents.csv_agent import CSVAnalyticsAgent
from agentchem.agents.molecular_agent import MolecularAgent
from agentchem.agents.retrieval_agent import RetrievalAgent
from agentchem.agents.summarizer_agent import SummarizerAgent
from agentchem.analytics import AnalyticsService
from agentchem.chem import MolecularService
from agentchem.core.models import Answer
from agentchem.database import MetadataRepository
from agentchem.embeddings import Embedder
from agentchem.llm import LLMProvider
from agentchem.rag import RAGPipeline
from agentchem.vectorstore import VectorStore


class Orchestrator:
    def __init__(self, repo: MetadataRepository, embedder: Embedder,
                 store: VectorStore, llm: LLMProvider) -> None:
        self.rag = RAGPipeline(repo, embedder, store, llm)
        self.analytics = AnalyticsService()
        self.chem = MolecularService()
        self.llm = llm
        self.repo = repo
        self.agents = [
            RetrievalAgent(), CSVAnalyticsAgent(), MolecularAgent(), SummarizerAgent(),
        ]
        self.coordinator = Coordinator(self.agents)

    def handle(self, query: str, payload: dict[str, object] | None = None) -> Answer:
        ctx = AgentContext(rag=self.rag, analytics=self.analytics, chem=self.chem,
                           llm=self.llm, repo=self.repo, payload=payload or {})
        start = time.perf_counter()
        ranking = self.coordinator.ranked(query, ctx)
        agent = self.coordinator.route(query, ctx)
        result = agent.run(query, ctx)
        latency = round((time.perf_counter() - start) * 1000, 2)
        return Answer(
            query=query, answer=result.output, citations=result.citations,
            confidence=result.confidence,
            agent_route=[agent.name] + [n for n, _ in ranking if n != agent.name],
            steps=result.steps, tokens_used=int(result.data.get("tokens", 0)),
            latency_ms=latency,
        )
