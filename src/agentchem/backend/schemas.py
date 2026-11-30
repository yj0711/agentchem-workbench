"""API request/response schemas."""
from __future__ import annotations

from pydantic import BaseModel


class AskRequest(BaseModel):
    query: str
    smiles: str | None = None


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    n_chunks: int
    deduplicated: bool = False
