"""Core domain models."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DocType(str, Enum):
    PDF = "pdf"
    CSV = "csv"
    JSON = "json"
    MARKDOWN = "markdown"
    TEXT = "text"
    LOG = "log"


class Document(BaseModel):
    doc_id: str
    filename: str
    doc_type: DocType
    n_chunks: int = 0
    created_at: str = Field(default_factory=_now)
    sha256: str = ""


class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    filename: str
    ordinal: int
    text: str
    page: int | None = None
    section: str | None = None


class Citation(BaseModel):
    filename: str
    chunk_id: str
    page: int | None = None
    section: str | None = None
    score: float
    excerpt: str = ""


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float

    def citation(self) -> Citation:
        return Citation(filename=self.chunk.filename, chunk_id=self.chunk.chunk_id,
                        page=self.chunk.page, section=self.chunk.section, score=self.score,
                        excerpt=self.chunk.text)


class AgentStep(BaseModel):
    agent: str
    action: str
    detail: str = ""
    latency_ms: float = 0.0
    ts: str = Field(default_factory=_now)


class DatasetSource(BaseModel):
    filename: str
    sha256: str


class Answer(BaseModel):
    query: str
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    confidence: float = 0.0
    agent_route: list[str] = Field(default_factory=list)
    steps: list[AgentStep] = Field(default_factory=list)
    tokens_used: int = 0
    dataset: DatasetSource | None = None
    latency_ms: float = 0.0
