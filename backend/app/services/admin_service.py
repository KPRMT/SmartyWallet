"""Admin operations: catalog management, wallet oversight, manual adjustments."""
from __future__ import annotations

import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.models import (
    DiscountRule,
    MerchantGroup,
    Store,
    TxnType,
    Wallet,
    WalletTransaction,
)
from app.repositories.catalog_repo import (
    DiscountRuleRepository,
    MerchantGroupRepository,
    StoreRepository,
)
from app.repositories.wallet_repo import TransactionRepository, WalletRepository

TWO_PLACES = Decimal("0.01")


class AdminService:
    def __init__(self, db: Session):
        self.db = db
        self.groups = MerchantGroupRepository(db)
        self.stores = StoreRepository(db)
        self.rules = DiscountRuleRepository(db)
        self.wallets = WalletRepository(db)
        self.txns = TransactionRepository(db)

    # ----------------------------------------------------- merchant groups
    def create_group(self, *, name: str, slug: str, description: str | None) -> MerchantGroup:
        if self.groups.get_by_slug(slug):
            raise ConflictError("Slug already in use", code="SLUG_TAKEN")
        return self.groups.create(name=name, slug=slug, description=description)

    def list_groups(self) -> list[MerchantGroup]:
        return self.groups.list()

    # -------------------------------------------------------------- stores
    def create_store(
        self, *, merchant_group_id: uuid.UUID, name: str, code: str, is_online: bool
    ) -> Store:
        if not self.groups.get(merchant_group_id):
            raise NotFoundError("Merchant group not found", code="GROUP_NOT_FOUND")
        return self.stores.create(
            merchant_group_id=merchant_group_id, name=name, code=code, is_online=is_online
        )

    def list_stores(self, merchant_group_id: uuid.UUID) -> list[Store]:
        return self.stores.list_by_group(merchant_group_id)

    # ------------------------------------------------------ discount rules
    def create_rule(self, payload: dict) -> DiscountRule:
        group_id = payload["merchant_group_id"]
        if not self.groups.get(group_id):
            raise NotFoundError("Merchant group not found", code="GROUP_NOT_FOUND")
        store_id = payload.get("store_id")
        if store_id is not None:
            store = self.stores.get(store_id)
            if not store or store.merchant_group_id != group_id:
                raise ValidationError("store_id must belong to merchant_group_id")
        return self.rules.create(**payload)

    def list_rules(
        self,
        *,
        merchant_group_id: uuid.UUID | None = None,
        store_id: uuid.UUID | None = None,
    ) -> list[DiscountRule]:
        return self.rules.list(merchant_group_id=merchant_group_id, store_id=store_id)

    # --------------------------------------------------------- wallet views
    def list_wallets(
        self,
        *,
        merchant_group_id: uuid.UUID | None = None,
        user_id: uuid.UUID | None = None,
    ) -> list[Wallet]:
        return self.wallets.list_admin(
            merchant_group_id=merchant_group_id, user_id=user_id
        )

    def list_transactions(
        self,
        *,
        merchant_group_id: uuid.UUID | None = None,
        store_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[WalletTransaction]:
        return self.txns.list_admin(
            merchant_group_id=merchant_group_id,
            store_id=store_id,
            limit=limit,
            offset=offset,
        )

    # --------------------------------------------------- manual adjustment
    def adjust_wallet(
        self,
        *,
        admin_id: uuid.UUID,
        user_id: uuid.UUID,
        merchant_group_id: uuid.UUID,
        amount: Decimal,
        reason: str,
    ) -> tuple[Wallet, WalletTransaction]:
        amount = amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        if amount == 0:
            raise ValidationError("Adjustment amount cannot be zero")

        wallet = self.wallets.get_for_update(user_id, merchant_group_id)
        if not wallet:
            raise NotFoundError("Wallet not found", code="WALLET_NOT_FOUND")

        new_balance = wallet.balance + amount
        if new_balance < 0:
            raise ValidationError(
                f"Adjustment would make balance negative ({new_balance})",
                code="NEGATIVE_BALANCE",
            )
        wallet.balance = new_balance

        credit = amount if amount > 0 else Decimal("0.00")
        debit = -amount if amount < 0 else Decimal("0.00")
        txn = self.txns.add(
            WalletTransaction(
                wallet_id=wallet.id,
                user_id=user_id,
                store_id=None,
                type=TxnType.adjustment,
                amount_paid=Decimal("0.00"),
                bonus_amount=Decimal("0.00"),
                credit=credit,
                debit=debit,
                balance_after=wallet.balance,
                reference="ADMIN_ADJUSTMENT",
                notes=reason,
                created_by=admin_id,
            )
        )
        return wallet, txn
