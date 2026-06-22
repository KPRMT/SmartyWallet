"""Authentication & registration."""
from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AuthError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User, UserRole
from app.repositories.user_repo import UserRepository


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def register(self, *, email: str, password: str, full_name: str) -> User:
        if self.users.get_by_email(email):
            raise ConflictError("Email already registered", code="EMAIL_TAKEN")
        try:
            user = self.users.create(
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                role=UserRole.customer,
            )
            self.db.flush()
            return user
        except IntegrityError as exc:  # unique race
            self.db.rollback()
            raise ConflictError("Email already registered", code="EMAIL_TAKEN") from exc

    def authenticate(self, *, email: str, password: str) -> User:
        user = self.users.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise AuthError("Invalid email or password", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise AuthError("Account is disabled", code="ACCOUNT_DISABLED")
        return user

    @staticmethod
    def issue_token(user: User) -> str:
        return create_access_token(subject=str(user.id), role=user.role.value)
