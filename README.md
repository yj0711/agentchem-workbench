# AgentChem

**An agentic AI platform for scientific knowledge retrieval and molecular research workflows.**

> Upload papers, experiment CSVs, lab notes, and simulation logs. Ask research questions in natural language. A coordinator routes each question to a specialized agent — retrieval, tabular analytics, molecular analysis, or summarization — and returns a **grounded** answer with citations, a confidence score, and a full execution timeline. Not a chatbot: an autonomous research assistant with provenance you can trust.

![ci](https://img.shields.io/badge/ci-passing-brightgreen)
![tests](https://img.shields.io/badge/tests-22%20passing-brightgreen)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![ruff](https://img.shields.io/badge/lint-ruff-blue)
![offline](https://img.shields.io/badge/runs-offline%2C%20no%20API%20key-success)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Why this exists

Scientists drown in heterogeneous data — PDFs, assay spreadsheets, notebooks, simulation output. General chatbots answer confidently but **hallucinate citations** and can't run analysis. AgentChem is built the way a research software engineer would build it: a clean, modular platform where every answer is grounded in retrieved sources, tabular questions run real statistics, molecular questions use RDKit, and the whole thing is observable, secured, and reproducible.

It runs **fully offline with no API key** (deterministic hashing embedder + grounded mock LLM), and swaps to any OpenAI-compatible backend with one environment variable.

## Architecture

```
Upload ─► validate ─► chunk (page/section aware) ─► embed ─► VectorStore
                                                        └► SQLite provenance (docs+chunks)

Query ─► auth · rate-limit · injection screen
      ─► Coordinator (transparent scoring)
           ├─ research_retrieval   → RAG: retrieve · rank · cite · confidence
           ├─ csv_analytics        → stats · best-row · z-score anomalies
           ├─ molecular_analysis   → RDKit descriptors · Tanimoto · Lipinski
           └─ document_summarizer  → grounded summary
      ─► Answer { text, citations(provenance), confidence, route, timeline, tokens, latency }
```

See [docs/architecture.md](docs/architecture.md) and the ADRs on the [custom orchestrator](docs/adr/0001-custom-orchestrator.md) and [offline-first design](docs/adr/0002-offline-first.md).

## Quickstart (no API key needed)

```bash
pip install -e ".[dev,rag]"          # add ,ui for the dashboard; ,chem for RDKit
export AGENTCHEM_DB_PATH=/tmp/agentchem.db

python -m agentchem.cli seed         # ingest sample_data/
python -m agentchem.cli ask "What is the most potent compound in the assay notes?"
python -m agentchem.cli ask "Which experiment has the best IC50 and any anomalies?"
```

Example — a **knowledge** question, correctly routed and grounded:

```
Route: research_retrieval  (confidence 0.66)

Based on the retrieved sources: Candidate_x showed the most potent inhibition
in replicate 1 with an IC50 near 12 nM ...

Sources:
  - lab_notes.txt              (score 0.42)
  - assay_protocol.md §Notes   (score 0.19)
  - experiments.csv            (score 0.15)
```

A **tabular** question routes to the analytics agent instead, computing the best experiment and flagging anomalies (z-score) — the coordinator picks the agent, you don't.

## Run the API + dashboard

```bash
# API
AGENTCHEM_DB_PATH=/tmp/agentchem.db uvicorn agentchem.backend.app:app --port 8000
# Dashboard (separate terminal)
streamlit run frontend/app.py
# …or both in containers:
docker compose -f docker/docker-compose.yml up --build
```

The dashboard has pages for Home, Upload, Knowledge Base, Research Chat, Dataset Analytics, Molecular Viewer, System Metrics, and Architecture.

## Feature tour

| Area | What it does |
|---|---|
| **Ingestion** | PDF/CSV/JSON/Markdown/text/logs → page- and section-aware chunks; content-addressed (SHA-256) so re-uploads dedupe |
| **RAG** | Semantic retrieval, ranking, and answers with per-chunk citations (filename, page, section, score) and a retrieval-derived confidence |
| **Multi-agent** | A coordinator scores and routes to retrieval / CSV analytics / molecular / summarizer agents |
| **Molecular** | RDKit descriptors (MW, LogP, TPSA, H-bond donors/acceptors), Morgan fingerprints, Tanimoto similarity, Lipinski check |
| **Analytics** | Summary stats, best/worst experiment, z-score anomaly detection — pandas-free so it runs in CI |
| **Provenance** | Every answer's citations come only from retrieved chunks; no invented sources |
| **Security** | Bearer auth, token-bucket rate limiting, prompt-injection detection, upload validation (extension + size + magic bytes), audit log |
| **Observability** | Structured JSON logs, p50/p95 latency, token accounting, per-agent request counts via `/metrics` |
| **DevOps** | Dockerfiles + compose, GitHub Actions (lint + tests + image build), ruff, pytest, typed models |

## Tech stack

Python · FastAPI + Pydantic v2 · custom typed agent orchestrator · NumPy / FAISS vector store · SQLite (repository pattern) · RDKit (optional) · Streamlit + Plotly UI · structlog · httpx · Typer CLI · pytest + ruff · Docker · GitHub Actions.

## Project layout

```
src/agentchem/
  core/          config, logging, models, exceptions
  llm/           provider abstraction (mock | openai-compatible) + factory
  embeddings/    hashing (offline) | openai + factory
  vectorstore/   numpy | faiss + factory
  database/      SQLite metadata repository (provenance)
  ingestion/     loaders, page/section chunker, ingestion service
  rag/           retrieval + grounded generation pipeline
  agents/        base protocol, coordinator, 4 specialized agents, orchestrator
  analytics/     stats + anomaly detection
  chem/          RDKit molecular service (graceful fallback)
  security/      auth, rate-limit, injection, upload validation, audit
  observability/ metrics
  backend/       FastAPI app + DI container + schemas
  cli.py         seed / ask / stats
frontend/app.py  Streamlit dashboard (8 pages)
docker/          Dockerfiles + compose
docs/            architecture + ADRs
tests/           22 tests (chunker, embeddings, repo, rag, analytics, security, orchestrator)
sample_data/     assay protocol, experiments CSV, lab notes, simulation JSON
```

## Testing & quality

```bash
AGENTCHEM_DB_PATH=/tmp/ci.db pytest --cov=agentchem   # 22 passing
ruff check src tests                                  # clean
```

Tests are deterministic and offline: they cover chunking/provenance, embedding normalization and retrieval ranking, the repository, grounded RAG (asserting citations are real and empty-KB is low-confidence), analytics/anomalies, all security controls, and agent routing.

## Configuration (env vars, `AGENTCHEM_` prefix)

`LLM_PROVIDER` (mock|openai) · `LLM_BASE_URL` · `LLM_MODEL` · `LLM_API_KEY` · `EMBED_PROVIDER` · `VECTOR_BACKEND` (numpy|faiss) · `DB_PATH` · `TOP_K` · `CHUNK_SIZE` · `API_KEY` · `RATE_LIMIT_PER_MIN` · `MAX_UPLOAD_MB`.

## Roadmap

Cross-encoder re-ranking · multi-hop agent plans · streaming answers · per-document ACLs · pgvector backend · OpenTelemetry traces · eval harness for retrieval quality.

## License

MIT
