"""Use case: upload and index a document.

The upload is saved with status UPLOADED and the method returns at once.
Indexing runs later as a background task (see api/routers/documents.py),
so a slow indexing never blocks the chat.
"""
from __future__ import annotations

import os
import uuid

from app.application.ingestion_pipeline import IngestionPipeline
from app.domain.entities import Document, DocumentStatus
from app.domain.ports import DocumentRepository, VectorStore


class IngestionService:
    def __init__(
        self,
        documents: DocumentRepository,
        pipeline: IngestionPipeline,
        vector_store: VectorStore,
        upload_dir: str,
    ) -> None:
        self.documents = documents
        self.pipeline = pipeline
        self.vector_store = vector_store
        self.upload_dir = upload_dir

    def register_upload(self, course_id: int, filename: str, content: bytes) -> Document:
        os.makedirs(self.upload_dir, exist_ok=True)
        safe_name = os.path.basename(filename) or "document.pdf"
        path = os.path.join(self.upload_dir, f"{uuid.uuid4().hex}_{safe_name}")
        with open(path, "wb") as f:
            f.write(content)
        return self.documents.add(
            Document(id=None, course_id=course_id, filename=safe_name, path=path)
        )

    def index(self, document_id: int) -> None:
        """Run the pipeline. Called in the background."""
        document = self.documents.get(document_id)
        if document is None:
            return
        self.vector_store.delete_document(document_id)  # re-indexing starts clean
        self.pipeline.run(document)

    def reindex(self, document_id: int) -> Document | None:
        document = self.documents.get(document_id)
        if document is None:
            return None
        self.documents.update_status(document_id, DocumentStatus.UPLOADED, error=None)
        return self.documents.get(document_id)

    def delete(self, document_id: int) -> None:
        document = self.documents.get(document_id)
        if document is None:
            return
        self.vector_store.delete_document(document_id)
        self.documents.delete(document_id)
        try:
            os.remove(document.path)
        except OSError:
            pass
