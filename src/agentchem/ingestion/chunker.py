"""Structure-aware text chunker with page/section tracking."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class TextChunk:
    text: str
    page: int | None
    section: str | None


_PAGE_RE = re.compile(r"\[\[page:(\d+)\]\]")
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*)$")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[TextChunk]:
    """Split into overlapping windows while tracking current page and markdown section."""
    chunks: list[TextChunk] = []
    page: int | None = None
    section: str | None = None
    buffer: list[str] = []
    if chunk_size <= 0 or overlap < 0:
        raise ValueError("chunk_size must be positive and overlap nonnegative")
    stride = chunk_size - min(overlap, chunk_size - 1)

    def flush() -> None:
        block = "\n".join(buffer).strip()
        for start in range(0, len(block), stride):
            end = start + chunk_size
            passage = block[start:end].strip()
            if passage:
                chunks.append(TextChunk(text=passage, page=page, section=section))
            if end >= len(block):
                break
        buffer.clear()

    for line in text.splitlines():
        pm = _PAGE_RE.search(line)
        if pm:
            flush()
            page = int(pm.group(1))
            section = None
            line = _PAGE_RE.sub("", line)
        hm = _HEADING_RE.match(line)
        if hm:
            flush()
            section = hm.group(2).strip()
        buffer.append(line)
    flush()
    return chunks
