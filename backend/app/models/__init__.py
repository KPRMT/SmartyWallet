"""SQLAlchemy ORM models for SmartyWallet."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# --------------------------------------------------------------------------- #
# Enums (must match the PG enum types created in db/init.sql)
# --------------------------------------------------------------------------- #
class UserRole(str, enum.Enum):
    customer = "customer"
    admin = "admin"


class TxnType(str, enum.Enum):
    recharge = "recharge"
    spend = "spend"
    adjustment = "adjustment"


class RuleType(str, enum.Enum):
    recharge_bonus = "recharge_bonus"
    spend_discount = "spend_discount"


class OrderStatus(str, enum.Enum):
    completed = "completed"
    reversed = "reversed"


def _uuid_col(*args, **kw) -> Mapped[uuid.UUID]:
    return mapped_column(PG_UUID(as_uuid=True), *args, **kw)


# Reusable enum column factory bound to the existing PG types (create_type=False)
def _enum(py_enum, name):
    return SAEnum(py_enum, name=name, create_type=False, validate_strings=True)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = _uuid_col(nullable=True)
    updated_by: Mapped[uuid.UUID | None] = _uuid_col(nullable=True)


# --------------------------------------------------------------------------- #
class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    email: Mapped[str] = mapped_column(String, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[UserRole] = mapped_column(_enum(UserRole, "user_role"), default=UserRole.customer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    wallets: Mapped[list["Wallet"]] = relationship(back_populates="user")


class MerchantGroup(Base, TimestampMixin):
    __tablename__ = "merchant_groups"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    name: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    stores: Mapped[list["Store"]] = relationship(back_populates="merchant_group")


class Store(Base, TimestampMixin):
    __tablename__ = "stores"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    merchant_group_id: Mapped[uuid.UUID] = _uuid_col(
        ForeignKey("merchant_groups.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    is_online: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    merchant_group: Mapped["MerchantGroup"] = relationship(back_populates="stores")


class Wallet(Base, TimestampMixin):
    __tablename__ = "wallets"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("users.id"), nullable=False)
    merchant_group_id: Mapped[uuid.UUID] = _uuid_col(
        ForeignKey("merchant_groups.id"), nullable=False
    )
    balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship(back_populates="wallets")
    merchant_group: Mapped["MerchantGroup"] = relationship()

    __table_args__ = (CheckConstraint("balance >= 0", name="ck_wallets_balance_nonneg"),)


class DiscountRule(Base, TimestampMixin):
    __tablename__ = "discount_rules"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    merchant_group_id: Mapped[uuid.UUID] = _uuid_col(
        ForeignKey("merchant_groups.id"), nullable=False
    )
    store_id: Mapped[uuid.UUID | None] = _uuid_col(ForeignKey("stores.id"), nullable=True)
    rule_type: Mapped[RuleType] = mapped_column(_enum(RuleType, "rule_type"), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    min_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    percent: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class StoreItem(Base, TimestampMixin):
    __tablename__ = "store_items"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    store_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("stores.id"), nullable=False)
    sku: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    wallet_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("wallets.id"), nullable=False)
    user_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("users.id"), nullable=False)
    store_id: Mapped[uuid.UUID | None] = _uuid_col(ForeignKey("stores.id"), nullable=True)
    type: Mapped[TxnType] = mapped_column(_enum(TxnType, "txn_type"), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    bonus_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    credit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    debit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = _uuid_col(nullable=True)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("users.id"), nullable=False)
    store_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("stores.id"), nullable=False)
    wallet_transaction_id: Mapped[uuid.UUID | None] = _uuid_col(
        ForeignKey("wallet_transactions.id"), nullable=True
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    total_charged: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(
        _enum(OrderStatus, "order_status"), default=OrderStatus.completed, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = _uuid_col(nullable=True)

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[uuid.UUID] = _uuid_col(primary_key=True, server_default=func.gen_random_uuid())
    order_id: Mapped[uuid.UUID] = _uuid_col(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    store_item_id: Mapped[uuid.UUID | None] = _uuid_col(ForeignKey("store_items.id"), nullable=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")


__all__ = [
    "UserRole", "TxnType", "RuleType", "OrderStatus",
    "User", "MerchantGroup", "Store", "Wallet", "DiscountRule",
    "StoreItem", "WalletTransaction", "Order", "OrderItem",
]
