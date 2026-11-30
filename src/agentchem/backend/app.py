"""FastAPI backend for AgentChem."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile

from agentchem.backend.container import container
from agentchem.backend.schemas import AskRequest, UploadResponse
from agentchem.core.config import settings
from agentchem.core.exceptions import SecurityError
from agentchem.core.logging import configure_logging, get_logger
from agentchem.core.models import Answer
from agentchem.security import detect_prompt_injection, validate_query, validate_upload

configure_logging()
log = get_logger("agentchem.api")

app = FastAPI(title="AgentChem", version="0.1.0",
              description="Agentic AI platform for scientific research workflows")


@app.on_event("startup")
def _startup() -> None:
    container.rehydrate()


def require_auth(authorization: Annotated[str | None, Header()] = None) -> str:
    if authorization != f"Bearer {settings.api_key}":
        raise HTTPException(status_code=401, detail="invalid or missing bearer token")
    return "client"


def rate_limit(client: Annotated[str, Depends(require_auth)]) -> str:
    if not container.rate_limiter.allow(client):
        raise HTTPException(status_code=429, detail="rate limit exceeded")
    return client


@app.get("/healthz")
def healthz() -> dict[str, object]:
    d, c = container.repo.count()
    return {"status": "ok", "documents": d, "chunks": c, "vectors": container.store.size(),
            "llm": settings.llm_provider, "rdkit": container.orchestrator.chem.available}


@app.get("/metrics")
def metrics(_: Annotated[str, Depends(require_auth)]) -> dict[str, object]:
    return container.metrics.snapshot()


@app.get("/documents")
def documents(_: Annotated[str, Depends(require_auth)]) -> list[dict[str, object]]:
    return [d.model_dump() for d in container.repo.list_documents()]


@app.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile, _: Annotated[str, Depends(rate_limit)]) -> UploadResponse:
    data = await file.read()
    name = file.filename or "upload.bin"
    try:
        validate_upload(name, data)
    except SecurityError as exc:
        container.audit.record("upload.rejected", filename=name, reason=str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    before, _c = container.repo.count()
    doc = container.ingestion.ingest(name, data)
    after, _c2 = container.repo.count()
    return UploadResponse(doc_id=doc.doc_id, filename=doc.filename,
                          n_chunks=doc.n_chunks, deduplicated=(after == before))


@app.post("/ask", response_model=Answer)
def ask(req: AskRequest, _: Annotated[str, Depends(rate_limit)]) -> Answer:
    try:
        query = validate_query(req.query)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    hits = detect_prompt_injection(query)
    if hits:
        container.audit.record("query.injection_blocked", patterns=hits)
        raise HTTPException(status_code=400, detail="query blocked: potential prompt injection")
    payload: dict[str, object] = {}
    if req.smiles:
        payload["smiles"] = req.smiles
    answer = container.orchestrator.handle(query, payload)
    container.metrics.record(answer.agent_route[0] if answer.agent_route else "none",
                             answer.latency_ms, answer.tokens_used)
    log.info("ask", agent=answer.agent_route[:1], confidence=answer.confidence)
    return answer
