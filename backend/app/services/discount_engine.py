"""
Discount & bonus engine — pure functions over rule lists.

No DB access here: callers pass in the candidate rules, the engine decides which
apply. This keeps the money math unit-testable in isolation.

Conventions
-----------
* ``percent`` on a rule is a fraction in [0, 1] (0.05 == 5%).
* Money is ``Decimal`` and results are quantized to 2 dp (banker's-safe ROUND_HALF_UP).
* Recharge: effective bonus = best applicable GROUP tier + best applicable STORE
  override (store stacks ON TOP of the group tier, per spec).
* Spend: the most specific applicable discount wins — a store-level rule overrides
  the group-level rule; ties broken by priority then percent.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.models import DiscountRule

TWO_PLACES = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class RechargeQuote:
    amount_paid: Decimal
    group_percent: Decimal
    store_percent: Decimal
    effective_percent: Decimal
    bonus_amount: Decimal
    wallet_credit: Decimal


@dataclass(frozen=True)
class SpendQuote:
    subtotal: Decimal
    discount_percent: Decimal
    discount_amount: Decimal
    total_charged: Decimal


def _best_tier(rules: list[DiscountRule], amount: Decimal) -> DiscountRule | None:
    """Highest-value applicable rule whose min_amount threshold is met."""
    applicable = [r for r in rules if amount >= r.min_amount]
    if not applicable:
        return None
    # Prefer higher percent, then higher min_amount tier, then higher priority.
    return max(applicable, key=lambda r: (r.percent, r.min_amount, r.priority))


def quote_recharge(
    amount_paid: Decimal,
    *,
    rules: list[DiscountRule],
    store_id: uuid.UUID | None,
) -> RechargeQuote:
    """Compute the bonus for a recharge.

    ``rules`` is every active ``recharge_bonus`` rule for the merchant group.
    Group-level rules have ``store_id is None``; store overrides have it set.
    """
    group_rules = [r for r in rules if r.store_id is None]
    store_rules = (
        [r for r in rules if r.store_id == store_id] if store_id is not None else []
    )

    group_tier = _best_tier(group_rules, amount_paid)
    store_tier = _best_tier(store_rules, amount_paid)

    group_percent = group_tier.percent if group_tier else Decimal("0")
    store_percent = store_tier.percent if store_tier else Decimal("0")
    effective = group_percent + store_percent

    bonus = _money(amount_paid * effective)
    credit = _money(amount_paid + bonus)
    return RechargeQuote(
        amount_paid=_money(amount_paid),
        group_percent=group_percent,
        store_percent=store_percent,
        effective_percent=effective,
        bonus_amount=bonus,
        wallet_credit=credit,
    )


def quote_spend(
    subtotal: Decimal,
    *,
    rules: list[DiscountRule],
    store_id: uuid.UUID,
) -> SpendQuote:
    """Compute the spend-time discount for a cart subtotal at a given store.

    The most specific applicable rule wins: a store-level rule overrides the
    group-level rule. Discounts do NOT stack at spend time.
    """
    store_rules = [r for r in rules if r.store_id == store_id]
    group_rules = [r for r in rules if r.store_id is None]

    chosen = _best_tier(store_rules, subtotal) or _best_tier(group_rules, subtotal)
    percent = chosen.percent if chosen else Decimal("0")

    discount = _money(subtotal * percent)
    total = _money(subtotal - discount)
    return SpendQuote(
        subtotal=_money(subtotal),
        discount_percent=percent,
        discount_amount=discount,
        total_charged=total,
    )
