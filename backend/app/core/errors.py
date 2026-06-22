"""Domain exceptions mapped to HTTP responses in main.py."""
from __future__ import annotations


class AppError(Exception):
    """Base domain error. `code` is a stable machine-readable string."""

    status_code: int = 400
    code: str = "BAD_REQUEST"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


class AuthError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"


class InsufficientFundsError(AppError):
    status_code = 422
    code = "INSUFFICIENT_FUNDS"


class ValidationError(AppError):
    status_code = 422
    code = "VALIDATION_ERROR"
