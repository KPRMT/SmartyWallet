"""Admin-facing schemas: merchant groups, stores, discount rules, adjustments."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models import RuleType
from app.schemas.common import ORMModel


# ----------------------- Merchant groups ---------------------------------- #
class MerchantGroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    description: str | None = None


class MerchantGroupOut(ORMModel):
    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    is_active: bool


# ----------------------- Stores ------------------------------------------- #
class StoreCreate(BaseModel):
    merchant_group_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=40)
    is_online: bool = False


class StoreOut(ORMModel):
    id: uuid.UUID
    merchant_group_id: uuid.UUID
    name: str
    code: str
    is_online: bool
    is_active: bool


# ----------------------- Discount rules ----------------------------------- #
class DiscountRuleCreate(BaseModel):
    merchant_group_id: uuid.UUID
    store_id: uuid.UUID | None = None
    rule_type: RuleType
    name: str = Field(min_length=1, max_length=200)
    min_amount: Decimal = Field(ge=0, default=Decimal("0"))
    percent: Decimal = Field(ge=0, le=1, description="Fraction 0..1 (0.05 = 5%)")
    priority: int = 0
    is_active: bool = True


class DiscountRuleOut(ORMModel):
    id: uuid.UUID
    merchant_group_id: uuid.UUID
    store_id: uuid.UUID | None
    rule_type: RuleType
    name: str
    min_amount: Decimal
    percent: Decimal
    priority: int
    is_active: bool


# ----------------------- Wallet adjustment -------------------------------- #
class WalletAdjustRequest(BaseModel):
    user_id: uuid.UUID
    merchant_group_id: uuid.UUID
    amount: Decimal = Field(description="Positive to credit, negative to debit")
    reason: str = Field(min_length=3, max_length=500)


class WalletAdjustResponse(BaseModel):
    wallet_id: uuid.UUID
    amount: Decimal
    new_balance: Decimal
    transaction_id: uuid.UUID


# ----------------------- Admin wallet/txn views --------------------------- #
class AdminWalletOut(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    merchant_group_id: uuid.UUID
    balance: Decimal
    currency: str
    created_at: datetime
