"""Request and response models of the REST API (Pydantic)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str = ""


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    role: str
    full_name: str


class CourseIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""


class CourseOut(BaseModel):
    id: int
    name: str
    description: str
    teacher_id: int


class DocumentOut(BaseModel):
    id: int
    course_id: int
    filename: str
    status: str
    pages: int
    chunks: int
    error: str | None
    uploaded_at: datetime


class QuestionIn(BaseModel):
    question: str = Field(min_length=2, max_length=2000)


class CitationOut(BaseModel):
    filename: str
    page: int
    extract: str
    score: float


class AnswerOut(BaseModel):
    interaction_id: int | None
    answer: str
    citations: list[CitationOut]
    answered_from_material: bool
    latency_ms: int


class FeedbackIn(BaseModel):
    useful: bool


class InteractionOut(BaseModel):
    id: int
    question: str
    answer: str
    answered_from_material: bool
    latency_ms: int
    useful: bool | None
    created_at: datetime


class StatsOut(BaseModel):
    questions: int
    answered_from_material: int
    refused: int
    median_latency_ms: int
    rated_useful: int
    rated_not_useful: int
    not_useful: list[InteractionOut]
