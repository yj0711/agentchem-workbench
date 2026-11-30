"""SQLite metadata repository (Repository pattern).

Stores document and chunk metadata separately from vectors, so provenance
(filename, page, section, ordinal, hash) is queryable and never guessed.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from agentchem.core.models import Chunk, DocType, Document

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    n_chunks INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL,
    page INTEGER,
    section TEXT,
    FOREIGN KEY (doc_id) REFERENCES documents(doc_id)
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
"""


class MetadataRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._path = str(db_path)
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    # --- documents ---
    def add_document(self, doc: Document) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO documents VALUES (?,?,?,?,?,?)",
            (doc.doc_id, doc.filename, doc.doc_type.value, doc.n_chunks,
             doc.created_at, doc.sha256),
        )
        self._conn.commit()

    def list_documents(self) -> list[Document]:
        rows = self._conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
        return [
            Document(doc_id=r["doc_id"], filename=r["filename"], doc_type=DocType(r["doc_type"]),
                     n_chunks=r["n_chunks"], created_at=r["created_at"], sha256=r["sha256"])
            for r in rows
        ]

    def document_by_hash(self, sha256: str) -> Document | None:
        r = self._conn.execute("SELECT * FROM documents WHERE sha256=?", (sha256,)).fetchone()
        if not r:
            return None
        return Document(doc_id=r["doc_id"], filename=r["filename"], doc_type=DocType(r["doc_type"]),
                        n_chunks=r["n_chunks"], created_at=r["created_at"], sha256=r["sha256"])

    # --- chunks ---
    def add_chunks(self, chunks: list[Chunk]) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?)",
            [(c.chunk_id, c.doc_id, c.filename, c.ordinal, c.text, c.page, c.section)
             for c in chunks],
        )
        self._conn.commit()

    def get_chunk(self, chunk_id: str) -> Chunk | None:
        r = self._conn.execute("SELECT * FROM chunks WHERE chunk_id=?", (chunk_id,)).fetchone()
        return self._row_to_chunk(r) if r else None

    def all_chunks(self) -> list[Chunk]:
        rows = self._conn.execute("SELECT * FROM chunks ORDER BY doc_id, ordinal").fetchall()
        return [self._row_to_chunk(r) for r in rows]

    def count(self) -> tuple[int, int]:
        d = self._conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        c = self._conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return d, c

    @staticmethod
    def _row_to_chunk(r: sqlite3.Row) -> Chunk:
        return Chunk(chunk_id=r["chunk_id"], doc_id=r["doc_id"], filename=r["filename"],
                     ordinal=r["ordinal"], text=r["text"], page=r["page"], section=r["section"])
