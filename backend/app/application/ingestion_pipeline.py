"""Ingestion pipeline (Template Method + Pipe-and-Filter).

IngestionPipeline.run() fixes the order of the steps:
    load -> split into chunks -> embed -> store
and publishes the status changes (Observer). Subclasses can change single
steps without changing the order. Each step takes the output of the previous
one, which is the pipe-and-filter idea.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from app.domain.entities import Chunk, Document, DocumentStatus, Page
from app.domain.events import DocumentStatusChanged, DocumentStatusPublisher
from app.domain.ports import ChunkingStrategy, DocumentLoader, EmbeddingProvider, VectorStore

log = logging.getLogger(__name__)


class IngestionPipeline(ABC):
    def __init__(self, publisher: DocumentStatusPublisher) -> None:
        self.publisher = publisher

    # ---- the template method -------------------------------------------------
    def run(self, document: Document) -> None:
        assert document.id is not None
        self.publisher.publish(DocumentStatusChanged(document.id, DocumentStatus.INDEXING))
        try:
            pages = self.load(document)
            chunks = self.split(document, pages)
            if not chunks:
                raise ValueError("No text found in the PDF (is it a scanned document?)")
            vectors = self.embed(chunks)
            self.store(chunks, vectors)
        except Exception as exc:  # any step can fail: mark the document as FAILED
            log.exception("Indexing failed for document %s", document.id)
            self.publisher.publish(
                DocumentStatusChanged(document.id, DocumentStatus.FAILED, error=str(exc)[:500])
            )
            return
        self.publisher.publish(
            DocumentStatusChanged(
                document.id, DocumentStatus.READY, pages=len(pages), chunks=len(chunks)
            )
        )

    # ---- the steps (primitive operations) -------------------------------------
    @abstractmethod
    def load(self, document: Document) -> list[Page]: ...

    @abstractmethod
    def split(self, document: Document, pages: list[Page]) -> list[Chunk]: ...

    @abstractmethod
    def embed(self, chunks: list[Chunk]) -> list[list[float]]: ...

    @abstractmethod
    def store(self, chunks: list[Chunk], vectors: list[list[float]]) -> None: ...


class PdfIngestionPipeline(IngestionPipeline):
    """Concrete pipeline for PDF files. Each step uses a port, so the
    concrete loader, chunking strategy, embedding model and vector store
    can be replaced through configuration."""

    def __init__(
        self,
        publisher: DocumentStatusPublisher,
        loader: DocumentLoader,
        chunking: ChunkingStrategy,
        embeddings: EmbeddingProvider,
        vector_store: VectorStore,
        batch_size: int = 32,
    ) -> None:
        super().__init__(publisher)
        self.loader = loader
        self.chunking = chunking
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.batch_size = batch_size

    def load(self, document: Document) -> list[Page]:
        return self.loader.load(document.path)

    def split(self, document: Document, pages: list[Page]) -> list[Chunk]:
        chunks: list[Chunk] = []
        for page in pages:
            for i, piece in enumerate(self.chunking.split(page.text)):
                if not piece.strip():
                    continue
                chunks.append(
                    Chunk(
                        id=f"d{document.id}-p{page.number}-c{i}",
                        course_id=document.course_id,
                        document_id=document.id,  # type: ignore[arg-type]
                        filename=document.filename,
                        page=page.number,
                        text=piece.strip(),
                    )
                )
        return chunks

    def embed(self, chunks: list[Chunk]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(chunks), self.batch_size):
            batch = chunks[start : start + self.batch_size]
            vectors.extend(self.embeddings.embed([c.text for c in batch]))
        return vectors

    def store(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        self.vector_store.add(chunks, vectors)
