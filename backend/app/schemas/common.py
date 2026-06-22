"""Shared schema primitives."""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

# Two-decimal money, non-negative by default at field level where needed.
Money = Decimal


class ORMModel(BaseModel):
    """Base for response models read from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    code: str
    message: str
