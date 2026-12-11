"""FastAPI dependencies (Dependency Injection with Depends).

A router writes, for example:
    rag: RAGService = Depends(get_rag_service)
and FastAPI calls get_rag_service() on each request and passes the result.
"""
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer

from app.domain.entities import Role, User

# Reads the token from the "Authorization: Bearer <token>" header of the request.
read_token = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ---- Services: taken from the Container created in main.py -------------------
def get_auth_service(request: Request):
    return request.app.state.container.auth_service


def get_course_service(request: Request):
    return request.app.state.container.course_service


def get_rag_service(request: Request):
    return request.app.state.container.rag_service


def get_ingestion_service(request: Request):
    return request.app.state.container.ingestion_service


# ---- Who is calling? ----------------------------------------------------------
def current_user(request: Request, token: str = Depends(read_token)) -> User:
    """Any logged-in user. Answers 401 if the token is missing or not valid."""
    auth = request.app.state.container.auth_service
    user = auth.user_from_token(token)
    if user is None:
        raise HTTPException(401, "Invalid or expired token")
    return user


def current_teacher(user: User = Depends(current_user)) -> User:
    """Only teachers. Answers 403 to students."""
    if user.role != Role.TEACHER:
        raise HTTPException(403, "Only teachers can do this")
    return user
