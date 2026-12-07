"""FastAPI dependencies (Dependency Injection with Depends)."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from app.api.container import Container
from app.application.auth_service import AuthError, AuthService
from app.application.course_service import CourseService
from app.application.ingestion_service import IngestionService
from app.application.rag_service import RAGService
from app.domain.entities import Role, User

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_auth_service(c: Container = Depends(get_container)) -> AuthService:
    return c.auth_service


def get_course_service(c: Container = Depends(get_container)) -> CourseService:
    return c.course_service


def get_rag_service(c: Container = Depends(get_container)) -> RAGService:
    return c.rag_service


def get_ingestion_service(c: Container = Depends(get_container)) -> IngestionService:
    return c.ingestion_service


def current_user(token: str = Depends(oauth2), auth: AuthService = Depends(get_auth_service)) -> User:
    try:
        return auth.user_from_token(token)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc


def current_teacher(user: User = Depends(current_user)) -> User:
    if user.role != Role.TEACHER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only teachers can do this")
    return user
