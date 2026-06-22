"""Wallet, recharge, spend, and transaction schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models import TxnType
from app.schemas.common import ORMModel


# ----------------------------- Wallet ------------------------------------- #
class WalletOut(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    merchant_group_id: uuid.UUID
    balance: Decimal
    currency: str


# ----------------------------- Recharge ----------------------------------- #
class RechargeRequest(BaseModel):
    merchant_group_id: uuid.UUID
    store_id: uuid.UUID | None = None
    amount_paid: Decimal = Field(gt=0, description="Cash tendered by the customer")
    reference: str | None = None

    @field_validator("amount_paid")
    @classmethod
    def _quantize(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))


class RechargeResponse(BaseModel):
    wallet_id: uuid.UUID
    amount_paid: Decimal
    bonus_percent: Decimal
    bonus_amount: Decimal
    wallet_credit: Decimal
    new_balance: Decimal
    transaction_id: uuid.UUID


# ----------------------------- Spend -------------------------------------- #
class SpendItem(BaseModel):
    store_item_id: uuid.UUID | None = None
    name: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(ge=0)

    @field_validator("unit_price")
    @classmethod
    def _quantize(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))


class SpendRequest(BaseModel):
    store_id: uuid.UUID
    items: list[SpendItem] = Field(min_length=1)
    reference: str | None = None


class SpendResponse(BaseModel):
    order_id: uuid.UUID
    transaction_id: uuid.UUID
    subtotal: Decimal
    discount_percent: Decimal
    discount_amount: Decimal
    total_charged: Decimal
    new_balance: Decimal


# ----------------------------- Transactions ------------------------------- #
class TransactionOut(ORMModel):
    id: uuid.UUID
    wallet_id: uuid.UUID
    store_id: uuid.UUID | None
    type: TxnType
    amount_paid: Decimal
    bonus_amount: Decimal
    credit: Decimal
    debit: Decimal
    balance_after: Decimal
    reference: str | None
    notes: str | None
    created_at: datetime


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    total: int
    limit: int
    offset: int
