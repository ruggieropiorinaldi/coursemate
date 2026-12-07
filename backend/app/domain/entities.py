"""Domain entities.

Plain Python objects with no reference to FastAPI, SQLAlchemy, Ollama or Chroma.
The other layers convert their own data to and from these classes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"


class DocumentStatus(str, Enum):
    UPLOADED = "UPLOADED"
    INDEXING = "INDEXING"
    READY = "READY"
    FAILED = "FAILED"


@dataclass
class User:
    id: int | None
    email: str
    password_hash: str
    role: Role
    full_name: str = ""


@dataclass
class Course:
    id: int | None
    name: str
    description: str
    teacher_id: int


@dataclass
class Document:
    id: int | None
    course_id: int
    filename: str
    path: str
    status: DocumentStatus = DocumentStatus.UPLOADED
    pages: int = 0
    chunks: int = 0
    error: str | None = None
    uploaded_at: datetime = field(default_factory=utc_now)


@dataclass
class Page:
    """Text of one PDF page. The page number is kept for citations."""
    number: int
    text: str


@dataclass
class Chunk:
    """A piece of text with the metadata needed to cite it."""
    id: str
    course_id: int
    document_id: int
    filename: str
    page: int
    text: str


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float  # similarity in [0, 1]; higher means more relevant


@dataclass
class Citation:
    filename: str
    page: int
    extract: str
    score: float


@dataclass
class Answer:
    text: str
    citations: list[Citation]
    answered_from_material: bool  # False when the system refuses ("not in the material")
    latency_ms: int = 0
    interaction_id: int | None = None


@dataclass
class Interaction:
    """One question and its answer, stored for statistics and evaluation."""
    id: int | None
    course_id: int
    user_id: int
    question: str
    answer: str
    answered_from_material: bool
    latency_ms: int
    useful: bool | None = None
    created_at: datetime = field(default_factory=utc_now)
