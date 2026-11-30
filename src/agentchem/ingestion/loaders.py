"""Document loaders producing (text, doc_type, page-map) from raw bytes/paths."""
from __future__ import annotations

import json
from pathlib import Path

from agentchem.core.exceptions import IngestionError
from agentchem.core.models import DocType

_EXT_MAP = {
    ".pdf": DocType.PDF,
    ".csv": DocType.CSV,
    ".json": DocType.JSON,
    ".md": DocType.MARKDOWN,
    ".markdown": DocType.MARKDOWN,
    ".txt": DocType.TEXT,
    ".log": DocType.LOG,
}


def detect_type(filename: str) -> DocType:
    ext = Path(filename).suffix.lower()
    if ext not in _EXT_MAP:
        raise IngestionError(f"unsupported file type: {ext}")
    return _EXT_MAP[ext]


def load_document(filename: str, data: bytes) -> tuple[str, DocType]:
    """Return (plain_text, doc_type). PDFs use pypdf when available."""
    dtype = detect_type(filename)
    if dtype is DocType.PDF:
        return _load_pdf(data), dtype
    if dtype is DocType.JSON:
        return _load_json(data), dtype
    return data.decode("utf-8", errors="replace"), dtype


def _load_pdf(data: bytes) -> str:
    try:
        import io

        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        parts = []
        for i, page in enumerate(reader.pages):
            parts.append(f"[[page:{i + 1}]]\n{page.extract_text() or ''}")
        return "\n".join(parts)
    except ImportError as exc:  # pragma: no cover
        raise IngestionError("install extra 'rag' (pypdf) to ingest PDFs") from exc


def _load_json(data: bytes) -> str:
    obj = json.loads(data.decode("utf-8", errors="replace"))
    return json.dumps(obj, indent=2, ensure_ascii=False)
