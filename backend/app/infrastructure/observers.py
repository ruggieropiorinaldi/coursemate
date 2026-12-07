"""Concrete observers of document status changes (Observer pattern)."""
from __future__ import annotations

import logging

from app.domain.events import DocumentStatusChanged, DocumentStatusObserver
from app.domain.ports import DocumentRepository

log = logging.getLogger("coursemate.documents")


class DatabaseStatusObserver(DocumentStatusObserver):
    """Saves each new status in the database. The frontend reads it from
    GET /api/courses/{id}/documents and shows it to the teacher."""

    def __init__(self, documents: DocumentRepository):
        self.documents = documents

    def on_status_changed(self, event: DocumentStatusChanged) -> None:
        self.documents.update_status(
            event.document_id, event.status, pages=event.pages, chunks=event.chunks,
            error=event.error,
        )


class LoggingStatusObserver(DocumentStatusObserver):
    """Writes each status change to the log (simple monitoring)."""

    def on_status_changed(self, event: DocumentStatusChanged) -> None:
        extra = f" error={event.error}" if event.error else ""
        if event.chunks is not None:
            extra += f" pages={event.pages} chunks={event.chunks}"
        log.info("document %s -> %s%s", event.document_id, event.status.value, extra)
