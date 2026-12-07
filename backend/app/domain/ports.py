"""Ports: the interfaces that the domain needs from the outside world.

Ports and Adapters (Cockburn): the core owns these interfaces, and the
infrastructure layer provides adapters that implement them.
LLMProvider, EmbeddingProvider and ChunkingStrategy are also the Strategy
interfaces: the concrete strategy is chosen at configuration time.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from .entities import (
    Chunk,
    Course,
    Document,
    DocumentStatus,
    Interaction,
    Page,
    RetrievedChunk,
    User,
)


# ---------------------------------------------------------------- AI services
class LLMProvider(ABC):
    """Strategy interface for the language model."""

    name: str = "llm"

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model answer for the given prompts."""


class EmbeddingProvider(ABC):
    """Strategy interface for the embedding model."""

    name: str = "embeddings"

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector for each text."""


class VectorStore(ABC):
    @abstractmethod
    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None: ...

    @abstractmethod
    def search(self, course_id: int, vector: list[float], k: int) -> list[RetrievedChunk]: ...

    @abstractmethod
    def delete_document(self, document_id: int) -> None: ...


class ChunkingStrategy(ABC):
    """Strategy interface for splitting page text into chunks."""

    name: str = "chunking"

    @abstractmethod
    def split(self, text: str) -> list[str]: ...


class DocumentLoader(ABC):
    @abstractmethod
    def load(self, path: str) -> list[Page]: ...


# ---------------------------------------------------------------- Repositories
class UserRepository(ABC):
    @abstractmethod
    def add(self, user: User) -> User: ...

    @abstractmethod
    def get(self, user_id: int) -> User | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> User | None: ...


class CourseRepository(ABC):
    @abstractmethod
    def add(self, course: Course) -> Course: ...

    @abstractmethod
    def get(self, course_id: int) -> Course | None: ...

    @abstractmethod
    def list_all(self) -> list[Course]: ...


class DocumentRepository(ABC):
    @abstractmethod
    def add(self, document: Document) -> Document: ...

    @abstractmethod
    def get(self, document_id: int) -> Document | None: ...

    @abstractmethod
    def list_by_course(self, course_id: int) -> list[Document]: ...

    @abstractmethod
    def update_status(
        self,
        document_id: int,
        status: DocumentStatus,
        *,
        pages: int | None = None,
        chunks: int | None = None,
        error: str | None = None,
    ) -> None: ...

    @abstractmethod
    def delete(self, document_id: int) -> None: ...


class InteractionRepository(ABC):
    @abstractmethod
    def add(self, interaction: Interaction) -> Interaction: ...

    @abstractmethod
    def get(self, interaction_id: int) -> Interaction | None: ...

    @abstractmethod
    def set_feedback(self, interaction_id: int, useful: bool) -> None: ...

    @abstractmethod
    def list_by_course(self, course_id: int) -> list[Interaction]: ...
