"""Observer pattern for document status changes.

The ingestion pipeline is the subject: it publishes each status change
(UPLOADED -> INDEXING -> READY / FAILED). Observers react to it, for example
by saving the new status in the database (which the frontend reads) or by
writing a log line. The pipeline does not know who is listening.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from .entities import DocumentStatus


@dataclass
class DocumentStatusChanged:
    document_id: int
    status: DocumentStatus
    pages: int | None = None
    chunks: int | None = None
    error: str | None = None


class DocumentStatusObserver(ABC):
    @abstractmethod
    def on_status_changed(self, event: DocumentStatusChanged) -> None: ...


class DocumentStatusPublisher:
    """Subject: keeps a list of observers and notifies them."""

    def __init__(self) -> None:
        self._observers: list[DocumentStatusObserver] = []

    def subscribe(self, observer: DocumentStatusObserver) -> None:
        self._observers.append(observer)

    def unsubscribe(self, observer: DocumentStatusObserver) -> None:
        self._observers.remove(observer)

    def publish(self, event: DocumentStatusChanged) -> None:
        for observer in list(self._observers):
            observer.on_status_changed(event)
