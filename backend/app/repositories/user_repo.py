"""User persistence."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User, UserRole


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = select(User).where(User.id == user_id, User.is_deleted.is_(False))
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(
            User.email == email, User.is_deleted.is_(False)
        )
        return self.db.scalar(stmt)

    def create(
        self, *, email: str, password_hash: str, full_name: str,
        role: UserRole = UserRole.customer,
    ) -> User:
        user = User(
            email=email, password_hash=password_hash,
            full_name=full_name, role=role,
        )
        self.db.add(user)
        self.db.flush()
        return user
