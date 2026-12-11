"""Use cases for users: register, login, and finding the user from a token.

Passwords are never saved as plain text: only their bcrypt hash is stored.
After login the user gets a JWT token, a signed string that says who the user
is and when the token expires. The frontend sends it with every request.
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.domain.entities import Role, User
from app.domain.ports import UserRepository


class AuthError(Exception):
    """Raised with a message that can be shown to the user."""


class AuthService:
    def __init__(self, users: UserRepository, secret: str, expire_minutes: int = 600):
        self.users = users
        self.secret = secret
        self.expire_minutes = expire_minutes

    # ---- passwords ---------------------------------------------------------------
    def hash_password(self, password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    def check_password(self, password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode(), password_hash.encode())

    # ---- register and login ------------------------------------------------------
    def register(self, email: str, password: str, full_name: str,
                 role: Role = Role.STUDENT) -> User:
        email = email.strip().lower()
        if self.users.get_by_email(email):
            raise AuthError("This email is already registered")
        if len(password) < 6:
            raise AuthError("The password must have at least 6 characters")
        new_user = User(id=None, email=email, password_hash=self.hash_password(password),
                        role=role, full_name=full_name)
        return self.users.add(new_user)

    def ensure_user(self, email: str, password: str, full_name: str, role: Role) -> User:
        """Creates the user only if it does not exist yet (used for the default teacher)."""
        existing = self.users.get_by_email(email.strip().lower())
        if existing:
            return existing
        return self.register(email, password, full_name, role)

    def login(self, email: str, password: str) -> str:
        """Returns a JWT token, or raises AuthError if email or password are wrong."""
        user = self.users.get_by_email(email.strip().lower())
        if user is None or not self.check_password(password, user.password_hash):
            raise AuthError("Wrong email or password")
        return self.create_token(user)

    # ---- tokens ------------------------------------------------------------------
    def create_token(self, user: User) -> str:
        expires = datetime.now(timezone.utc) + timedelta(minutes=self.expire_minutes)
        payload = {"sub": str(user.id), "role": user.role.value, "exp": expires}
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def user_from_token(self, token: str) -> User | None:
        """Returns the user written in the token, or None if the token is not valid
        (wrong signature, expired, or the user does not exist any more)."""
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
        except jwt.PyJWTError:
            return None
        return self.users.get(int(payload["sub"]))
