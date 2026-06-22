"""Wallet, transaction, and order persistence."""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Wallet, WalletTransaction


class WalletRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, wallet_id: uuid.UUID) -> Wallet | None:
        return self.db.scalar(
            select(Wallet).where(Wallet.id == wallet_id, Wallet.is_deleted.is_(False))
        )

    def get_for_user_group(
        self, user_id: uuid.UUID, merchant_group_id: uuid.UUID
    ) -> Wallet | None:
        return self.db.scalar(
            select(Wallet).where(
                Wallet.user_id == user_id,
                Wallet.merchant_group_id == merchant_group_id,
                Wallet.is_deleted.is_(False),
            )
        )

    def get_for_update(
        self, user_id: uuid.UUID, merchant_group_id: uuid.UUID
    ) -> Wallet | None:
        """Row-locked fetch (SELECT ... FOR UPDATE) for atomic balance changes."""
        return self.db.scalar(
            select(Wallet)
            .where(
                Wallet.user_id == user_id,
                Wallet.merchant_group_id == merchant_group_id,
                Wallet.is_deleted.is_(False),
            )
            .with_for_update()
        )

    def list_by_user(self, user_id: uuid.UUID) -> list[Wallet]:
        return list(
            self.db.scalars(
                select(Wallet).where(
                    Wallet.user_id == user_id, Wallet.is_deleted.is_(False)
                )
            )
        )

    def list_admin(
        self,
        *,
        merchant_group_id: uuid.UUID | None = None,
        user_id: uuid.UUID | None = None,
    ) -> list[Wallet]:
        stmt = select(Wallet).where(Wallet.is_deleted.is_(False))
        if merchant_group_id is not None:
            stmt = stmt.where(Wallet.merchant_group_id == merchant_group_id)
        if user_id is not None:
            stmt = stmt.where(Wallet.user_id == user_id)
        return list(self.db.scalars(stmt.order_by(Wallet.created_at)))

    def create(
        self, *, user_id: uuid.UUID, merchant_group_id: uuid.UUID, currency: str = "USD"
    ) -> Wallet:
        wallet = Wallet(
            user_id=user_id,
            merchant_group_id=merchant_group_id,
            balance=Decimal("0.00"),
            currency=currency,
        )
        self.db.add(wallet)
        self.db.flush()
        return wallet


class TransactionRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, txn: WalletTransaction) -> WalletTransaction:
        self.db.add(txn)
        self.db.flush()
        return txn

    def list_for_wallet(
        self,
        wallet_id: uuid.UUID,
        *,
        store_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[WalletTransaction], int]:
        base = select(WalletTransaction).where(WalletTransaction.wallet_id == wallet_id)
        if store_id is not None:
            base = base.where(WalletTransaction.store_id == store_id)
        total = self.db.scalar(
            select(func.count()).select_from(base.subquery())
        ) or 0
        rows = list(
            self.db.scalars(
                base.order_by(WalletTransaction.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return rows, total

    def list_admin(
        self,
        *,
        merchant_group_id: uuid.UUID | None = None,
        store_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[WalletTransaction]:
        stmt = select(WalletTransaction)
        if store_id is not None:
            stmt = stmt.where(WalletTransaction.store_id == store_id)
        if merchant_group_id is not None:
            stmt = stmt.join(Wallet, Wallet.id == WalletTransaction.wallet_id).where(
                Wallet.merchant_group_id == merchant_group_id
            )
        return list(
            self.db.scalars(
                stmt.order_by(WalletTransaction.created_at.desc()).limit(limit).offset(offset)
            )
        )


class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, order: Order, items: list[OrderItem]) -> Order:
        self.db.add(order)
        self.db.flush()
        for item in items:
            item.order_id = order.id
            self.db.add(item)
        self.db.flush()
        return order
