"""Ingestion service: bytes -> text -> chunks -> embeddings -> store + metadata.

Content-addressed by SHA-256 so re-uploading a file is idempotent (dedup) and
provenance always ties a chunk back to an exact source document.
"""
from __future__ import annotations

import hashlib
import uuid

from agentchem.core.config import settings
from agentchem.core.logging import get_logger
from agentchem.core.models import Chunk, Document
from agentchem.database import MetadataRepository
from agentchem.embeddings import Embedder
from agentchem.ingestion.chunker import chunk_text
from agentchem.ingestion.loaders import load_document
from agentchem.vectorstore import VectorStore

log = get_logger("agentchem.ingestion")


class IngestionService:
    def __init__(self, repo: MetadataRepository, embedder: Embedder, store: VectorStore) -> None:
        self.repo = repo
        self.embedder = embedder
        self.store = store

    def ingest(self, filename: str, data: bytes) -> Document:
        sha = hashlib.sha256(data).hexdigest()
        existing = self.repo.document_by_hash(sha)
        if existing is not None:
            log.info("ingest.dedup", filename=filename, doc_id=existing.doc_id)
            return existing

        text, dtype = load_document(filename, data)
        raw_chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
        doc_id = uuid.uuid4().hex[:12]
        chunks = [
            Chunk(chunk_id=f"{doc_id}-{i}", doc_id=doc_id, filename=filename, ordinal=i,
                  text=c.text, page=c.page, section=c.section)
            for i, c in enumerate(raw_chunks)
        ]
        if chunks:
            vectors = self.embedder.embed([c.text for c in chunks])
            self.store.add([c.chunk_id for c in chunks], vectors)
            self.repo.add_chunks(chunks)

        doc = Document(doc_id=doc_id, filename=filename, doc_type=dtype,
                       n_chunks=len(chunks), sha256=sha)
        self.repo.add_document(doc)
        log.info("ingest.done", filename=filename, doc_id=doc_id, n_chunks=len(chunks))
        return doc
