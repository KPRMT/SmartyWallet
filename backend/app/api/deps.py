"""FastAPI dependencies: DB session, current user, role guards."""
from __future__ import annotations

import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AuthError, ForbiddenError
from app.core.security import decode_access_token
from app.models import User, UserRole
from app.repositories.user_repo import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise AuthError("Missing bearer token", code="MISSING_TOKEN")
    payload = decode_access_token(creds.credentials)
    if not payload or "sub" not in payload:
        raise AuthError("Invalid or expired token", code="INVALID_TOKEN")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, TypeError):
        raise AuthError("Invalid token subject", code="INVALID_TOKEN")

    user = UserRepository(db).get_by_id(user_id)
    if not user or not user.is_active:
        raise AuthError("User not found or inactive", code="USER_INACTIVE")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.admin:
        raise ForbiddenError("Admin privileges required", code="ADMIN_REQUIRED")
    return user
