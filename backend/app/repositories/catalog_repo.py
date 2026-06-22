"""Merchant groups, stores, store items, and discount rules persistence."""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DiscountRule, MerchantGroup, RuleType, Store, StoreItem


class MerchantGroupRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, group_id: uuid.UUID) -> MerchantGroup | None:
        return self.db.scalar(
            select(MerchantGroup).where(
                MerchantGroup.id == group_id, MerchantGroup.is_deleted.is_(False)
            )
        )

    def get_by_slug(self, slug: str) -> MerchantGroup | None:
        return self.db.scalar(
            select(MerchantGroup).where(
                MerchantGroup.slug == slug, MerchantGroup.is_deleted.is_(False)
            )
        )

    def list(self) -> list[MerchantGroup]:
        return list(
            self.db.scalars(
                select(MerchantGroup)
                .where(MerchantGroup.is_deleted.is_(False))
                .order_by(MerchantGroup.created_at)
            )
        )

    def create(self, *, name: str, slug: str, description: str | None) -> MerchantGroup:
        group = MerchantGroup(name=name, slug=slug, description=description)
        self.db.add(group)
        self.db.flush()
        return group


class StoreRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, store_id: uuid.UUID) -> Store | None:
        return self.db.scalar(
            select(Store).where(Store.id == store_id, Store.is_deleted.is_(False))
        )

    def list_by_group(self, group_id: uuid.UUID) -> list[Store]:
        return list(
            self.db.scalars(
                select(Store)
                .where(Store.merchant_group_id == group_id, Store.is_deleted.is_(False))
                .order_by(Store.created_at)
            )
        )

    def create(
        self, *, merchant_group_id: uuid.UUID, name: str, code: str, is_online: bool
    ) -> Store:
        store = Store(
            merchant_group_id=merchant_group_id, name=name, code=code, is_online=is_online
        )
        self.db.add(store)
        self.db.flush()
        return store


class StoreItemRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_store(self, store_id: uuid.UUID) -> list[StoreItem]:
        return list(
            self.db.scalars(
                select(StoreItem).where(
                    StoreItem.store_id == store_id, StoreItem.is_deleted.is_(False)
                )
            )
        )

    def create(
        self, *, store_id: uuid.UUID, sku: str, name: str, price: Decimal
    ) -> StoreItem:
        item = StoreItem(store_id=store_id, sku=sku, name=name, price=price)
        self.db.add(item)
        self.db.flush()
        return item


class DiscountRuleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, rule_id: uuid.UUID) -> DiscountRule | None:
        return self.db.scalar(
            select(DiscountRule).where(
                DiscountRule.id == rule_id, DiscountRule.is_deleted.is_(False)
            )
        )

    def list(
        self,
        *,
        merchant_group_id: uuid.UUID | None = None,
        store_id: uuid.UUID | None = None,
    ) -> list[DiscountRule]:
        stmt = select(DiscountRule).where(DiscountRule.is_deleted.is_(False))
        if merchant_group_id is not None:
            stmt = stmt.where(DiscountRule.merchant_group_id == merchant_group_id)
        if store_id is not None:
            stmt = stmt.where(DiscountRule.store_id == store_id)
        return list(self.db.scalars(stmt.order_by(DiscountRule.priority.desc())))

    def for_recharge(
        self, *, merchant_group_id: uuid.UUID
    ) -> list[DiscountRule]:
        """All active recharge_bonus rules for a group (group-level + store overrides)."""
        return self._active(merchant_group_id, RuleType.recharge_bonus)

    def for_spend(self, *, merchant_group_id: uuid.UUID) -> list[DiscountRule]:
        """All active spend_discount rules for a group."""
        return self._active(merchant_group_id, RuleType.spend_discount)

    def _active(self, group_id: uuid.UUID, rule_type: RuleType) -> list[DiscountRule]:
        return list(
            self.db.scalars(
                select(DiscountRule).where(
                    DiscountRule.merchant_group_id == group_id,
                    DiscountRule.rule_type == rule_type,
                    DiscountRule.is_active.is_(True),
                    DiscountRule.is_deleted.is_(False),
                )
            )
        )

    def create(self, **kw) -> DiscountRule:
        rule = DiscountRule(**kw)
        self.db.add(rule)
        self.db.flush()
        return rule
