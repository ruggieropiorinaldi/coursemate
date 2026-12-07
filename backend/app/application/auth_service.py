"""Use cases for users: register, login, token check."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.domain.entities import Role, User
from app.domain.ports import UserRepository


class AuthError(Exception):
    pass


class AuthService:
    def __init__(self, users: UserRepository, secret: str, expire_minutes: int = 600) -> None:
        self.users = users
        self.secret = secret
        self.expire_minutes = expire_minutes

    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    @staticmethod
    def check_password(password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode(), password_hash.encode())

    def register(self, email: str, password: str, full_name: str, role: Role = Role.STUDENT) -> User:
        email = email.strip().lower()
        if self.users.get_by_email(email):
            raise AuthError("This email is already registered")
        if len(password) < 6:
            raise AuthError("The password must have at least 6 characters")
        return self.users.add(
            User(id=None, email=email, password_hash=self.hash_password(password), role=role,
                 full_name=full_name)
        )

    def ensure_user(self, email: str, password: str, full_name: str, role: Role) -> User:
        existing = self.users.get_by_email(email.strip().lower())
        return existing or self.register(email, password, full_name, role)

    def login(self, email: str, password: str) -> str:
        user = self.users.get_by_email(email.strip().lower())
        if user is None or not self.check_password(password, user.password_hash):
            raise AuthError("Wrong email or password")
        return self.create_token(user)

    def create_token(self, user: User) -> str:
        payload = {
            "sub": str(user.id),
            "role": user.role.value,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=self.expire_minutes),
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def user_from_token(self, token: str) -> User:
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
        except jwt.PyJWTError as exc:
            raise AuthError("Invalid or expired token") from exc
        user = self.users.get(int(payload["sub"]))
        if user is None:
            raise AuthError("User not found")
        return user
