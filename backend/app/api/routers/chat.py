"""Endpoints for asking a question and for rating an answer."""
import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import current_user, get_course_service, get_rag_service
from app.api.schemas import AnswerOut, CitationOut, FeedbackIn, QuestionIn
from app.application.course_service import CourseService, NotFound, PermissionDenied
from app.application.rag_service import RAGService
from app.domain.entities import User

router = APIRouter(prefix="/api", tags=["chat"])
log = logging.getLogger(__name__)


@router.post("/courses/{course_id}/ask", response_model=AnswerOut)
def ask(course_id: int, body: QuestionIn, user: User = Depends(current_user),
        courses: CourseService = Depends(get_course_service),
        rag: RAGService = Depends(get_rag_service)):
    try:
        courses.get(course_id)  # 404 if the course does not exist
    except NotFound as e:
        raise HTTPException(404, str(e))

    try:
        answer = rag.ask(course_id, user.id, body.question.strip())  # the Facade: one call
    except httpx.HTTPError:
        log.exception("Model service error")
        raise HTTPException(503, "The language model is not reachable. "
                                 "Is Ollama running and is the model downloaded?")

    citations = [CitationOut(filename=c.filename, page=c.page, extract=c.extract, score=c.score)
                 for c in answer.citations]
    return AnswerOut(interaction_id=answer.interaction_id, answer=answer.text,
                     citations=citations, answered_from_material=answer.answered_from_material,
                     latency_ms=answer.latency_ms)


@router.post("/interactions/{interaction_id}/feedback", status_code=204)
def feedback(interaction_id: int, body: FeedbackIn, user: User = Depends(current_user),
             courses: CourseService = Depends(get_course_service)):
    """The student rates one of his answers as useful or not useful."""
    try:
        courses.give_feedback(user, interaction_id, body.useful)
    except NotFound as e:
        raise HTTPException(404, str(e))
    except PermissionDenied as e:
        raise HTTPException(403, str(e))
