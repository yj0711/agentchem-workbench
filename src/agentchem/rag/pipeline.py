"""Retrieval-Augmented Generation with strict source attribution.

Every answer carries citations (filename, chunk_id, page, section, score) drawn
ONLY from retrieved chunks -- the LLM is never asked to invent references. A
confidence score is derived from retrieval similarity, so low-grounding answers
are visibly low-confidence.
"""
from __future__ import annotations

from agentchem.core.models import Answer, Citation, RetrievedChunk
from agentchem.database import MetadataRepository
from agentchem.embeddings import Embedder
from agentchem.llm import ChatMessage, LLMProvider
from agentchem.vectorstore import VectorStore

_SYSTEM = (
    "You are a scientific research assistant. Answer ONLY from the provided context. "
    "If the context is insufficient, say so. Never invent citations or facts."
)


class RAGPipeline:
    def __init__(self, repo: MetadataRepository, embedder: Embedder,
                 store: VectorStore, llm: LLMProvider) -> None:
        self.repo = repo
        self.embedder = embedder
        self.store = store
        self.llm = llm

    def retrieve(self, query: str, k: int = 4) -> list[RetrievedChunk]:
        qvec = self.embedder.embed([query])[0]
        hits = self.store.search(qvec, k)
        results: list[RetrievedChunk] = []
        for chunk_id, score in hits:
            chunk = self.repo.get_chunk(chunk_id)
            if chunk is not None:
                results.append(RetrievedChunk(chunk=chunk, score=round(score, 4)))
        return results

    def answer(self, query: str, k: int = 4) -> Answer:
        retrieved = self.retrieve(query, k)
        context = "\n\n".join(
            f"[{r.chunk.filename}"
            + (f" p.{r.chunk.page}" if r.chunk.page else "")
            + (f" §{r.chunk.section}" if r.chunk.section else "")
            + f"]\n{r.chunk.text}"
            for r in retrieved
        )
        prompt = f"CONTEXT:\n{context}\n\nQUESTION: {query}\n\nANSWER:"
        result = self.llm.complete(
            [ChatMessage("system", _SYSTEM), ChatMessage("user", prompt)]
        )
        citations = [
            Citation(filename=r.chunk.filename, chunk_id=r.chunk.chunk_id,
                     page=r.chunk.page, section=r.chunk.section, score=r.score)
            for r in retrieved
        ]
        confidence = round(_confidence(retrieved), 3)
        return Answer(query=query, answer=result.text, citations=citations,
                      confidence=confidence, tokens_used=result.tokens)


def _confidence(retrieved: list[RetrievedChunk]) -> float:
    if not retrieved:
        return 0.0
    top = retrieved[0].score
    coverage = min(1.0, len(retrieved) / 3)
    return max(0.0, min(1.0, 0.6 * top + 0.4 * coverage))
