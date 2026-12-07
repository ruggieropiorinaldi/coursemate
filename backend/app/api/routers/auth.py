from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import current_user, get_auth_service
from app.api.schemas import RegisterIn, TokenOut, UserOut
from app.application.auth_service import AuthError, AuthService
from app.domain.entities import Role, User

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _out(u: User) -> UserOut:
    return UserOut(id=u.id, email=u.email, role=u.role.value, full_name=u.full_name)  # type: ignore[arg-type]


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, auth: AuthService = Depends(get_auth_service)):
    """Anyone can register as a student. Teacher accounts are created by the maintainer."""
    try:
        return _out(auth.register(body.email, body.password, body.full_name, Role.STUDENT))
    except AuthError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc


@router.post("/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), auth: AuthService = Depends(get_auth_service)):
    try:
        return TokenOut(access_token=auth.login(form.username, form.password))
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return _out(user)
