"""Idempotent demo-data seeder.

Run:  python -m app.seed
Creates one merchant group ("Brand A") with two physical stores + one online
store, group recharge-bonus tiers, a store-level override, a spend discount, a
handful of catalog items, an admin, and a demo customer with a pre-funded wallet.

Safe to re-run: looks up existing rows by natural key before inserting.
"""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.core.logging import configure_logging, get_logger
from app.core.schema import apply_schema
from app.core.security import hash_password
from app.models import (
    DiscountRule,
    MerchantGroup,
    RuleType,
    Store,
    StoreItem,
    User,
    UserRole,
)
from app.schemas.wallet import SpendItem
from app.services.wallet_service import WalletService

log = get_logger("seed")


def _get_or_create(db, model, defaults=None, **filters):
    obj = db.scalar(select(model).filter_by(**filters))
    if obj:
        return obj, False
    params = {**filters, **(defaults or {})}
    obj = model(**params)
    db.add(obj)
    db.flush()
    return obj, True


def run() -> None:
    configure_logging()
    log.info("Applying schema (idempotent) ...")
    apply_schema(engine)

    db = SessionLocal()
    try:
        # ---- users ----
        admin, _ = _get_or_create(
            db, User, email="admin@smartywallet.app",
            defaults=dict(
                password_hash=hash_password("admin123"),
                full_name="Platform Admin",
                role=UserRole.admin,
            ),
        )
        alice, _ = _get_or_create(
            db, User, email="alice@smartywallet.app",
            defaults=dict(
                password_hash=hash_password("alice123"),
                full_name="Alice Customer",
                role=UserRole.customer,
            ),
        )

        # ---- merchant group ----
        group, _ = _get_or_create(
            db, MerchantGroup, slug="brand-a",
            defaults=dict(name="Brand A", description="Demo merchant ecosystem"),
        )

        # ---- stores ----
        store1, _ = _get_or_create(
            db, Store, merchant_group_id=group.id, code="S1",
            defaults=dict(name="Brand A — Downtown", is_online=False),
        )
        store2, _ = _get_or_create(
            db, Store, merchant_group_id=group.id, code="S2",
            defaults=dict(name="Brand A — Uptown", is_online=False),
        )
        online, _ = _get_or_create(
            db, Store, merchant_group_id=group.id, code="ONLINE",
            defaults=dict(name="Brand A — Online", is_online=True),
        )

        # ---- discount rules ----
        # Group recharge tiers: >= $100 -> 5%, >= $500 -> 10%
        _get_or_create(
            db, DiscountRule, merchant_group_id=group.id, store_id=None,
            rule_type=RuleType.recharge_bonus, name="Group tier 5% (>= $100)",
            defaults=dict(min_amount=Decimal("100.00"), percent=Decimal("0.05"), priority=10),
        )
        _get_or_create(
            db, DiscountRule, merchant_group_id=group.id, store_id=None,
            rule_type=RuleType.recharge_bonus, name="Group tier 10% (>= $500)",
            defaults=dict(min_amount=Decimal("500.00"), percent=Decimal("0.10"), priority=20),
        )
        # Store #2 override: extra +2% on recharge
        _get_or_create(
            db, DiscountRule, merchant_group_id=group.id, store_id=store2.id,
            rule_type=RuleType.recharge_bonus, name="Store #2 extra +2%",
            defaults=dict(min_amount=Decimal("100.00"), percent=Decimal("0.02"), priority=5),
        )
        # Store #1 spend discount: 5% off
        _get_or_create(
            db, DiscountRule, merchant_group_id=group.id, store_id=store1.id,
            rule_type=RuleType.spend_discount, name="Store #1 spend 5% off",
            defaults=dict(min_amount=Decimal("0.00"), percent=Decimal("0.05"), priority=10),
        )

        # ---- catalog items ----
        catalog = {
            store1.id: [("S1-COFFEE", "Coffee", "4.50"), ("S1-CAKE", "Cake Slice", "6.00")],
            store2.id: [("S2-TEA", "Tea", "3.50"), ("S2-SANDWICH", "Sandwich", "8.25")],
            online.id: [("ON-MUG", "Branded Mug", "12.00"), ("ON-BEANS", "Coffee Beans 1kg", "22.00")],
        }
        for store_id, items in catalog.items():
            for sku, name, price in items:
                _get_or_create(
                    db, StoreItem, store_id=store_id, sku=sku,
                    defaults=dict(name=name, price=Decimal(price)),
                )

        # ---- additional demo customers ----
        bob, _ = _get_or_create(
            db, User, email="bob@smartywallet.app",
            defaults=dict(
                password_hash=hash_password("bob123"),
                full_name="Bob Buyer", role=UserRole.customer,
            ),
        )
        carol, _ = _get_or_create(
            db, User, email="carol@smartywallet.app",
            defaults=dict(
                password_hash=hash_password("carol123"),
                full_name="Carol Customer", role=UserRole.customer,
            ),
        )

        # ---- realistic wallet activity via the real service (keeps the ledger
        #      consistent: every balance change has a matching transaction) ----
        svc = WalletService(db)

        def _ensure_activity(user, recharges, spends):
            if svc.wallets.get_for_user_group(user.id, group.id):
                return  # already has a wallet -> idempotent, skip
            for amount, store in recharges:
                svc.recharge(user_id=user.id, merchant_group_id=group.id,
                             amount_paid=Decimal(amount),
                             store_id=(store.id if store else None))
            for store, items in spends:
                svc.spend(user_id=user.id, store_id=store.id,
                          items=[SpendItem(name=n, quantity=q, unit_price=Decimal(p))
                                 for n, q, p in items])

        # Alice: recharged $200 (gets 5% tier), then bought coffee+cake at Store #1 (5% off)
        _ensure_activity(
            alice,
            recharges=[("200", None)],
            spends=[(store1, [("Coffee", 2, "4.50"), ("Cake Slice", 1, "6.00")])],
        )
        # Bob: recharged $500 at Store #2 (10% group + 2% store = 12%), spent at Store #2
        _ensure_activity(
            bob,
            recharges=[("500", store2)],
            spends=[(store2, [("Sandwich", 2, "8.25"), ("Tea", 1, "3.50")])],
        )
        # Carol: simple $100 recharge (5% tier), no spend yet
        _ensure_activity(carol, recharges=[("100", None)], spends=[])

        db.commit()
        log.info("Seed complete. Demo logins:")
        log.info("  Admin:    admin@smartywallet.app / admin123")
        log.info("  Customer: alice@smartywallet.app / alice123  (has recharge + spend history)")
        log.info("  Customer: bob@smartywallet.app   / bob123    (recharged $500 at Store #2)")
        log.info("  Customer: carol@smartywallet.app / carol123  ($100, no spend yet)")
        log.info("  Merchant group id: %s", group.id)
        log.info("  Stores: S1=%s  S2=%s  ONLINE=%s", store1.id, store2.id, online.id)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()
