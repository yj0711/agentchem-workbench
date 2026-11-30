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
    length = 0

    def flush() -> None:
        nonlocal buffer, length
        if buffer:
            chunks.append(TextChunk(text="\n".join(buffer).strip(), page=page, section=section))
            # keep an overlap tail
            tail = "\n".join(buffer)[-overlap:]
            buffer = [tail] if tail else []
            length = len(tail)

    for line in text.splitlines():
        pm = _PAGE_RE.search(line)
        if pm:
            page = int(pm.group(1))
            line = _PAGE_RE.sub("", line)
        hm = _HEADING_RE.match(line)
        if hm:
            flush()
            section = hm.group(2).strip()
        buffer.append(line)
        length += len(line) + 1
        if length >= chunk_size:
            flush()
    flush()
    return [c for c in chunks if c.text]
