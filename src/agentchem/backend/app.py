"""FastAPI backend for AgentChem."""
from __future__ import annotations

import csv
import hashlib
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from agentchem.backend.container import container
from agentchem.backend.schemas import AskRequest, UploadResponse
from agentchem.core.config import settings
from agentchem.core.exceptions import SecurityError
from agentchem.core.logging import configure_logging, get_logger
from agentchem.core.models import Answer, DatasetSource
from agentchem.security import detect_prompt_injection, validate_query, validate_upload

configure_logging()
log = get_logger("agentchem.api")

@asynccontextmanager
async def lifespan(_app: FastAPI):
    container.rehydrate()
    yield


app = FastAPI(title="AgentChem", version="0.1.0", lifespan=lifespan,
              description="Agentic AI platform for scientific research workflows")
_WEB = Path(__file__).with_name("web")
app.mount("/workbench-assets", StaticFiles(directory=_WEB), name="workbench-assets")


@app.get("/", include_in_schema=False)
def workbench() -> FileResponse:
    return FileResponse(_WEB / "index.html")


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
    return run_query(req.query, {"smiles": req.smiles} if req.smiles else {})


@app.post("/analyze-csv", response_model=Answer)
async def analyze_csv(file: UploadFile, query: Annotated[str, Form()],
                      _: Annotated[str, Depends(rate_limit)]) -> Answer:
    name = file.filename or ""
    if not name.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Select a .csv file.")
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    try:
        validate_upload(name, data)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        answer = run_query(query, {"csv_bytes": data})
    except csv.Error as exc:
        raise HTTPException(status_code=422, detail="The CSV could not be parsed.") from exc
    answer.dataset = DatasetSource(filename=name, sha256=hashlib.sha256(data).hexdigest())
    return answer


def run_query(raw_query: str, payload: dict[str, object]) -> Answer:
    try:
        query = validate_query(raw_query)
    except SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    hits = detect_prompt_injection(query)
    if hits:
        container.audit.record("query.injection_blocked", patterns=hits)
        raise HTTPException(status_code=400, detail="query blocked: potential prompt injection")
    answer = container.orchestrator.handle(query, payload)
    container.metrics.record(answer.agent_route[0] if answer.agent_route else "none",
                             answer.latency_ms, answer.tokens_used)
    log.info("ask", agent=answer.agent_route[:1], confidence=answer.confidence)
    return answer
