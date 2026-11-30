"""Input and file-upload validation."""
from __future__ import annotations

from pathlib import Path

from agentchem.core.config import settings
from agentchem.core.exceptions import SecurityError

_ALLOWED_EXT = {".pdf", ".csv", ".json", ".md", ".markdown", ".txt", ".log"}
_MAGIC = {
    b"%PDF": ".pdf",
}


def validate_query(query: str, max_len: int = 4000) -> str:
    q = query.strip()
    if not q:
        raise SecurityError("empty query")
    if len(q) > max_len:
        raise SecurityError(f"query exceeds {max_len} chars")
    return q


def validate_upload(filename: str, data: bytes) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in _ALLOWED_EXT:
        raise SecurityError(f"disallowed file type: {ext}")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise SecurityError(f"file exceeds {settings.max_upload_mb} MB")
    # Defense against extension spoofing for PDFs: check magic bytes.
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise SecurityError("file claims .pdf but lacks PDF magic bytes")
    if b"\x00" in data[:1024] and ext != ".pdf":
        raise SecurityError("binary content in a text-typed upload")
