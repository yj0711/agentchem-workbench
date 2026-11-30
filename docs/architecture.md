# AgentChem Architecture

## Data flow
```
Upload (PDF/CSV/JSON/MD/TXT/LOG)
  -> validate_upload (ext, size, magic bytes)
  -> load_document -> chunk_text (page/section tracking)
  -> Embedder (hashing default | OpenAI) -> VectorStore (numpy | FAISS)
  -> MetadataRepository (SQLite: documents + chunks, content-addressed)

Query
  -> validate_query + prompt-injection screen + rate limit
  -> Coordinator.route  (transparent scoring over agents.can_handle + payload hints)
  -> Specialized agent:
       research_retrieval  -> RAGPipeline (retrieve, rank, cite, confidence)
       csv_analytics       -> AnalyticsService (stats, best-row, z-score anomalies)
       molecular_analysis  -> MolecularService (RDKit descriptors, Tanimoto, Lipinski)
       document_summarizer -> RAG + LLM grounded summary
  -> Answer (answer, citations w/ provenance, confidence, agent route, timeline, tokens, latency)
```

## Design principles
- **Clean architecture / DI:** `backend/container.py` is the composition root; the
  domain (agents, rag, analytics) depends only on abstractions (`Embedder`,
  `VectorStore`, `LLMProvider`), each with a swappable factory.
- **Repository pattern:** provenance metadata lives in SQLite, separate from vectors.
- **Offline-first:** hashing embedder + mock LLM make the whole pipeline run and
  test deterministically with no API keys; swap to OpenAI-compatible via env vars.
- **Custom typed orchestration** (not LangGraph): a small protocol we own end to
  end — easier to review and free of framework churn. See ADR 0001.

## Why grounded, not chatty
Every answer's citations are drawn only from retrieved chunks, and confidence is
a function of retrieval similarity + coverage. A question with no supporting
context yields an explicit low-confidence "insufficient context" answer rather
than a hallucination.
