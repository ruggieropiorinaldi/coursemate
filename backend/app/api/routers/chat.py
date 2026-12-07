import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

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
        courses.get(course_id)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    try:
        answer = rag.ask(course_id, user.id, body.question.strip())  # type: ignore[arg-type]
    except httpx.HTTPError as exc:
        log.exception("Model service error")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "The language model is not reachable. Is Ollama running and is the "
                            "model downloaded?") from exc
    return AnswerOut(
        interaction_id=answer.interaction_id,
        answer=answer.text,
        citations=[CitationOut(**c.__dict__) for c in answer.citations],
        answered_from_material=answer.answered_from_material,
        latency_ms=answer.latency_ms,
    )


@router.post("/interactions/{interaction_id}/feedback", status_code=204)
def feedback(interaction_id: int, body: FeedbackIn, user: User = Depends(current_user),
             courses: CourseService = Depends(get_course_service)):
    try:
        courses.give_feedback(user, interaction_id, body.useful)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except PermissionDenied as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
