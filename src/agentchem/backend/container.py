"""Composition root: builds and wires all services (dependency injection).

A single place that constructs the concrete implementations chosen by config,
so the rest of the app depends only on abstractions.
"""
from __future__ import annotations

from agentchem.agents import Orchestrator
from agentchem.core.config import settings
from agentchem.database import MetadataRepository
from agentchem.embeddings import get_embedder
from agentchem.ingestion import IngestionService
from agentchem.llm import get_llm
from agentchem.observability import Metrics
from agentchem.security import AuditLog, RateLimiter
from agentchem.vectorstore import get_vector_store


class Container:
    def __init__(self) -> None:
        self.repo = MetadataRepository(settings.db_path)
        self.embedder = get_embedder()
        self.store = get_vector_store(dim=self.embedder.dim)
        self.llm = get_llm()
        self.ingestion = IngestionService(self.repo, self.embedder, self.store)
        self.orchestrator = Orchestrator(self.repo, self.embedder, self.store, self.llm)
        self.metrics = Metrics()
        self.rate_limiter = RateLimiter(settings.rate_limit_per_min)
        self.audit = AuditLog()

    def rehydrate(self) -> None:
        """Re-embed existing chunks into the (in-memory) vector store on startup."""
        chunks = self.repo.all_chunks()
        if chunks:
            vectors = self.embedder.embed([c.text for c in chunks])
            self.store.add([c.chunk_id for c in chunks], vectors)


container = Container()
