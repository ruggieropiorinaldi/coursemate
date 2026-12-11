"""Endpoints for register, login and "who am I"."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import current_user, get_auth_service
from app.api.schemas import RegisterIn, TokenOut, UserOut
from app.application.auth_service import AuthError, AuthService
from app.domain.entities import Role, User

router = APIRouter(prefix="/api/auth", tags=["auth"])


def to_user_out(u: User) -> UserOut:
    """Converts a domain User into the JSON answer (without the password hash)."""
    return UserOut(id=u.id, email=u.email, role=u.role.value, full_name=u.full_name)


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, auth: AuthService = Depends(get_auth_service)):
    """Anyone can register as a student. Teacher accounts are created by the maintainer."""
    try:
        return to_user_out(auth.register(body.email, body.password, body.full_name, Role.STUDENT))
    except AuthError as e:
        raise HTTPException(400, str(e))


@router.post("/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(),
          auth: AuthService = Depends(get_auth_service)):
    """Receives email (as 'username') and password, returns a JWT token."""
    try:
        return TokenOut(access_token=auth.login(form.username, form.password))
    except AuthError as e:
        raise HTTPException(401, str(e))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return to_user_out(user)
