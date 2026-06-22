"""Wallet operations: balance, recharge, spend. Closed-loop guarantees enforced here."""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, InsufficientFundsError, NotFoundError, ValidationError
from app.models import (
    Order,
    OrderItem,
    TxnType,
    Wallet,
    WalletTransaction,
)
from app.repositories.catalog_repo import (
    DiscountRuleRepository,
    MerchantGroupRepository,
    StoreRepository,
)
from app.repositories.wallet_repo import (
    OrderRepository,
    TransactionRepository,
    WalletRepository,
)
from app.schemas.wallet import SpendItem
from app.services import discount_engine


class WalletService:
    def __init__(self, db: Session):
        self.db = db
        self.wallets = WalletRepository(db)
        self.txns = TransactionRepository(db)
        self.orders = OrderRepository(db)
        self.groups = MerchantGroupRepository(db)
        self.stores = StoreRepository(db)
        self.rules = DiscountRuleRepository(db)

    # ---------------------------------------------------------------- wallet
    def get_or_create_wallet(
        self, user_id: uuid.UUID, merchant_group_id: uuid.UUID
    ) -> Wallet:
        group = self.groups.get(merchant_group_id)
        if not group:
            raise NotFoundError("Merchant group not found", code="GROUP_NOT_FOUND")
        wallet = self.wallets.get_for_user_group(user_id, merchant_group_id)
        if wallet is None:
            wallet = self.wallets.create(
                user_id=user_id, merchant_group_id=merchant_group_id
            )
        return wallet

    def list_wallets(self, user_id: uuid.UUID) -> list[Wallet]:
        return self.wallets.list_by_user(user_id)

    def get_balance(self, user_id: uuid.UUID, merchant_group_id: uuid.UUID) -> Wallet:
        wallet = self.wallets.get_for_user_group(user_id, merchant_group_id)
        if not wallet:
            raise NotFoundError("Wallet not found", code="WALLET_NOT_FOUND")
        return wallet

    # ------------------------------------------------------- closed-loop guard
    def _assert_store_in_group(self, store_id: uuid.UUID, merchant_group_id: uuid.UUID):
        store = self.stores.get(store_id)
        if not store:
            raise NotFoundError("Store not found", code="STORE_NOT_FOUND")
        if store.merchant_group_id != merchant_group_id:
            # Closed-loop: wallet value can only move within its own ecosystem.
            raise ForbiddenError(
                "Store does not belong to this wallet's merchant group",
                code="STORE_OUTSIDE_GROUP",
            )
        return store

    # --------------------------------------------------------------- recharge
    def recharge(
        self,
        *,
        user_id: uuid.UUID,
        merchant_group_id: uuid.UUID,
        amount_paid: Decimal,
        store_id: uuid.UUID | None = None,
        reference: str | None = None,
    ) -> tuple[WalletTransaction, discount_engine.RechargeQuote]:
        if amount_paid <= 0:
            raise ValidationError("amount_paid must be positive")

        # Ensure wallet exists, then lock its row for an atomic update.
        self.get_or_create_wallet(user_id, merchant_group_id)
        wallet = self.wallets.get_for_update(user_id, merchant_group_id)

        if store_id is not None:
            self._assert_store_in_group(store_id, merchant_group_id)

        rules = self.rules.for_recharge(merchant_group_id=merchant_group_id)
        quote = discount_engine.quote_recharge(
            amount_paid, rules=rules, store_id=store_id
        )

        wallet.balance = wallet.balance + quote.wallet_credit
        txn = self.txns.add(
            WalletTransaction(
                wallet_id=wallet.id,
                user_id=user_id,
                store_id=store_id,
                type=TxnType.recharge,
                amount_paid=quote.amount_paid,
                bonus_amount=quote.bonus_amount,
                credit=quote.wallet_credit,
                debit=Decimal("0.00"),
                balance_after=wallet.balance,
                reference=reference,
                notes=(
                    f"Recharge bonus {quote.effective_percent * 100:.2f}% "
                    f"(group {quote.group_percent * 100:.2f}% + "
                    f"store {quote.store_percent * 100:.2f}%)"
                ),
                created_by=user_id,
            )
        )
        return txn, quote

    # ------------------------------------------------------------------ spend
    def spend(
        self,
        *,
        user_id: uuid.UUID,
        store_id: uuid.UUID,
        items: list[SpendItem],
        reference: str | None = None,
    ) -> tuple[Order, WalletTransaction, discount_engine.SpendQuote]:
        store = self.stores.get(store_id)
        if not store:
            raise NotFoundError("Store not found", code="STORE_NOT_FOUND")
        merchant_group_id = store.merchant_group_id

        wallet = self.wallets.get_for_update(user_id, merchant_group_id)
        if not wallet:
            raise NotFoundError(
                "No wallet for this merchant group — recharge first",
                code="WALLET_NOT_FOUND",
            )

        subtotal = sum((i.unit_price * i.quantity for i in items), Decimal("0"))
        rules = self.rules.for_spend(merchant_group_id=merchant_group_id)
        quote = discount_engine.quote_spend(subtotal, rules=rules, store_id=store_id)

        if wallet.balance < quote.total_charged:
            raise InsufficientFundsError(
                f"Insufficient funds: balance {wallet.balance} < "
                f"required {quote.total_charged}",
                code="INSUFFICIENT_FUNDS",
            )

        wallet.balance = wallet.balance - quote.total_charged
        txn = self.txns.add(
            WalletTransaction(
                wallet_id=wallet.id,
                user_id=user_id,
                store_id=store_id,
                type=TxnType.spend,
                amount_paid=Decimal("0.00"),
                bonus_amount=Decimal("0.00"),
                credit=Decimal("0.00"),
                debit=quote.total_charged,
                balance_after=wallet.balance,
                reference=reference,
                notes=f"Spend discount {quote.discount_percent * 100:.2f}%",
                created_by=user_id,
            )
        )

        order_items = [
            OrderItem(
                store_item_id=i.store_item_id,
                name=i.name,
                quantity=i.quantity,
                unit_price=i.unit_price,
                line_total=(i.unit_price * i.quantity),
            )
            for i in items
        ]
        order = Order(
            user_id=user_id,
            store_id=store_id,
            wallet_transaction_id=txn.id,
            subtotal=quote.subtotal,
            discount_amount=quote.discount_amount,
            total_charged=quote.total_charged,
            created_by=user_id,
        )
        self.orders.add(order, order_items)
        return order, txn, quote

    # ----------------------------------------------------------- transactions
    def transactions(
        self,
        *,
        user_id: uuid.UUID,
        merchant_group_id: uuid.UUID,
        store_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[WalletTransaction], int]:
        wallet = self.wallets.get_for_user_group(user_id, merchant_group_id)
        if not wallet:
            raise NotFoundError("Wallet not found", code="WALLET_NOT_FOUND")
        return self.txns.list_for_wallet(
            wallet.id, store_id=store_id, limit=limit, offset=offset
        )
