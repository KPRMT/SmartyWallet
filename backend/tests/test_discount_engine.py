"""Pure unit tests for the discount engine. No DB — always runnable."""
from __future__ import annotations

import uuid
from decimal import Decimal

from app.models import DiscountRule, RuleType
from app.services import discount_engine

GROUP = uuid.uuid4()
STORE = uuid.uuid4()
OTHER_STORE = uuid.uuid4()


def _rule(*, store_id=None, rule_type, min_amount, percent, priority=0) -> DiscountRule:
    r = DiscountRule(
        merchant_group_id=GROUP,
        store_id=store_id,
        rule_type=rule_type,
        name="t",
        min_amount=Decimal(min_amount),
        percent=Decimal(percent),
        priority=priority,
    )
    return r


# --------------------------------------------------------------- recharge
def _recharge_rules():
    return [
        _rule(rule_type=RuleType.recharge_bonus, min_amount="100", percent="0.05"),
        _rule(rule_type=RuleType.recharge_bonus, min_amount="500", percent="0.10"),
        _rule(store_id=STORE, rule_type=RuleType.recharge_bonus, min_amount="100", percent="0.02"),
    ]


def test_recharge_below_threshold_no_bonus():
    q = discount_engine.quote_recharge(Decimal("50"), rules=_recharge_rules(), store_id=None)
    assert q.effective_percent == Decimal("0")
    assert q.bonus_amount == Decimal("0.00")
    assert q.wallet_credit == Decimal("50.00")


def test_recharge_group_tier_5_percent():
    q = discount_engine.quote_recharge(Decimal("100"), rules=_recharge_rules(), store_id=None)
    assert q.group_percent == Decimal("0.05")
    assert q.bonus_amount == Decimal("5.00")
    assert q.wallet_credit == Decimal("105.00")


def test_recharge_higher_tier_picked():
    q = discount_engine.quote_recharge(Decimal("500"), rules=_recharge_rules(), store_id=None)
    assert q.group_percent == Decimal("0.10")
    assert q.bonus_amount == Decimal("50.00")
    assert q.wallet_credit == Decimal("550.00")


def test_recharge_store_override_stacks_on_group():
    # $200 at STORE: group 5% + store +2% = 7%
    q = discount_engine.quote_recharge(Decimal("200"), rules=_recharge_rules(), store_id=STORE)
    assert q.group_percent == Decimal("0.05")
    assert q.store_percent == Decimal("0.02")
    assert q.effective_percent == Decimal("0.07")
    assert q.bonus_amount == Decimal("14.00")
    assert q.wallet_credit == Decimal("214.00")


def test_recharge_other_store_no_override():
    q = discount_engine.quote_recharge(Decimal("200"), rules=_recharge_rules(), store_id=OTHER_STORE)
    assert q.store_percent == Decimal("0")
    assert q.effective_percent == Decimal("0.05")


def test_recharge_rounding_half_up():
    rules = [_rule(rule_type=RuleType.recharge_bonus, min_amount="0", percent="0.075")]
    # 33.33 * 0.075 = 2.49975 -> 2.50
    q = discount_engine.quote_recharge(Decimal("33.33"), rules=rules, store_id=None)
    assert q.bonus_amount == Decimal("2.50")


# ----------------------------------------------------------------- spend
def _spend_rules():
    return [
        _rule(rule_type=RuleType.spend_discount, min_amount="0", percent="0.03"),       # group 3%
        _rule(store_id=STORE, rule_type=RuleType.spend_discount, min_amount="0", percent="0.05"),  # store 5%
    ]


def test_spend_no_rules_full_charge():
    q = discount_engine.quote_spend(Decimal("40"), rules=[], store_id=STORE)
    assert q.discount_amount == Decimal("0.00")
    assert q.total_charged == Decimal("40.00")


def test_spend_store_rule_overrides_group():
    q = discount_engine.quote_spend(Decimal("100"), rules=_spend_rules(), store_id=STORE)
    assert q.discount_percent == Decimal("0.05")
    assert q.discount_amount == Decimal("5.00")
    assert q.total_charged == Decimal("95.00")


def test_spend_group_rule_when_no_store_rule():
    q = discount_engine.quote_spend(Decimal("100"), rules=_spend_rules(), store_id=OTHER_STORE)
    assert q.discount_percent == Decimal("0.03")
    assert q.total_charged == Decimal("97.00")
