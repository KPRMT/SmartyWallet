"""
Production-grade end-to-end QA suite ("pay-right").

Exercises the real HTTP stack against a real PostgreSQL database. Grouped by
concern: money correctness, closed-loop containment, RBAC, validation, admin
controls, ledger invariants, and API-surface safety.

Skipped automatically unless TEST_DATABASE_URL points at a reachable Postgres
(see tests/conftest.py).
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from tests._helpers import (
    D,
    auth,
    create_group,
    create_rule,
    create_store,
    ledger_balance,
    login,
    make_admin,
    me,
    recharge,
    register,
    spend,
)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture
def admin_token(client, engine) -> str:
    make_admin(engine)
    return login(client, "admin@example.com", "admin123")


@pytest.fixture
def customer_token(client) -> str:
    return register(client, "alice@example.com", "alice123", "Alice")


@pytest.fixture
def world(client, admin_token):
    """Brand A: 2 stores, recharge tiers (5% >=100, 10% >=500),
    Store #2 recharge override +2%, Store #1 spend discount 5%."""
    g = create_group(client, admin_token, "Brand A", "brand-a")
    s1 = create_store(client, admin_token, g, "Downtown", "S1")
    s2 = create_store(client, admin_token, g, "Uptown", "S2")
    create_rule(client, admin_token, group_id=g, rule_type="recharge_bonus",
                name="5% >=100", percent="0.05", min_amount="100", priority=10)
    create_rule(client, admin_token, group_id=g, rule_type="recharge_bonus",
                name="10% >=500", percent="0.10", min_amount="500", priority=20)
    create_rule(client, admin_token, group_id=g, rule_type="recharge_bonus",
                name="S2 +2%", percent="0.02", min_amount="100", store_id=s2, priority=5)
    create_rule(client, admin_token, group_id=g, rule_type="spend_discount",
                name="S1 5% off", percent="0.05", min_amount="0", store_id=s1, priority=10)
    return {"group": g, "s1": s1, "s2": s2}


# --------------------------------------------------------------------------- #
# 1. Money correctness — recharge bonus
# --------------------------------------------------------------------------- #
class TestRechargeMath:
    def test_below_threshold_no_bonus(self, client, customer_token, world):
        r = recharge(client, customer_token, world["group"], "50")
        b = r.json()
        assert D(b["bonus_amount"]) == Decimal("0.00")
        assert D(b["new_balance"]) == Decimal("50.00")

    def test_group_tier_5pct(self, client, customer_token, world):
        b = recharge(client, customer_token, world["group"], "100").json()
        assert D(b["bonus_amount"]) == Decimal("5.00")
        assert D(b["new_balance"]) == Decimal("105.00")

    def test_higher_tier_10pct(self, client, customer_token, world):
        b = recharge(client, customer_token, world["group"], "500").json()
        assert D(b["bonus_amount"]) == Decimal("50.00")
        assert D(b["new_balance"]) == Decimal("550.00")

    def test_store_override_stacks(self, client, customer_token, world):
        # $200 at S2: group 5% + store 2% = 7% -> 14.00
        b = recharge(client, customer_token, world["group"], "200", store_id=world["s2"]).json()
        assert D(b["bonus_percent"]) == Decimal("0.07")
        assert D(b["bonus_amount"]) == Decimal("14.00")
        assert D(b["new_balance"]) == Decimal("214.00")

    def test_rounding_half_up(self, client, admin_token, customer_token):
        g = create_group(client, admin_token, "RoundCo", "roundco")
        create_rule(client, admin_token, group_id=g, rule_type="recharge_bonus",
                    name="7.5%", percent="0.075", min_amount="0")
        # 33.33 * 0.075 = 2.49975 -> 2.50
        b = recharge(client, customer_token, g, "33.33").json()
        assert D(b["bonus_amount"]) == Decimal("2.50")

    def test_repeated_recharges_accumulate_exactly(self, client, customer_token, world):
        for _ in range(10):
            recharge(client, customer_token, world["group"], "10.01")  # below tier, no bonus
        bal = client.get(
            "/wallet/balance", params={"merchant_group_id": world["group"]},
            headers=auth(customer_token),
        ).json()
        assert D(bal["balance"]) == Decimal("100.10")  # 10 * 10.01, no float drift


# --------------------------------------------------------------------------- #
# 2. Money correctness — spend discount
# --------------------------------------------------------------------------- #
class TestSpendMath:
    def test_store_discount_applied(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "200")
        b = spend(client, customer_token, world["s1"],
                  [{"name": "Coffee", "quantity": 2, "unit_price": "50"}]).json()
        assert D(b["subtotal"]) == Decimal("100.00")
        assert D(b["discount_amount"]) == Decimal("5.00")
        assert D(b["total_charged"]) == Decimal("95.00")
        assert D(b["new_balance"]) == Decimal("115.00")  # 210 - 95

    def test_no_discount_store_full_charge(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "200")
        b = spend(client, customer_token, world["s2"],
                  [{"name": "Tea", "quantity": 1, "unit_price": "40"}]).json()
        assert D(b["discount_amount"]) == Decimal("0.00")
        assert D(b["total_charged"]) == Decimal("40.00")

    def test_multi_line_subtotal(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "500")
        b = spend(client, customer_token, world["s1"], [
            {"name": "A", "quantity": 3, "unit_price": "10.10"},
            {"name": "B", "quantity": 1, "unit_price": "0.55"},
        ]).json()
        # subtotal = 30.30 + 0.55 = 30.85 ; 5% off = 1.5425 -> 1.54 ; total 29.31
        assert D(b["subtotal"]) == Decimal("30.85")
        assert D(b["discount_amount"]) == Decimal("1.54")
        assert D(b["total_charged"]) == Decimal("29.31")


# --------------------------------------------------------------------------- #
# 3. Insufficient funds — must not mutate state
# --------------------------------------------------------------------------- #
class TestInsufficientFunds:
    def test_rejected_and_balance_untouched(self, client, customer_token, world, engine):
        recharge(client, customer_token, world["group"], "100")  # balance 105
        before = client.get("/wallet/balance", params={"merchant_group_id": world["group"]},
                            headers=auth(customer_token)).json()
        r = spend(client, customer_token, world["s1"],
                  [{"name": "TV", "quantity": 1, "unit_price": "9999"}])
        assert r.status_code == 422
        assert r.json()["code"] == "INSUFFICIENT_FUNDS"
        after = client.get("/wallet/balance", params={"merchant_group_id": world["group"]},
                           headers=auth(customer_token)).json()
        assert D(after["balance"]) == D(before["balance"])  # unchanged

    def test_no_order_or_debit_written(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "100")
        spend(client, customer_token, world["s1"],
              [{"name": "TV", "quantity": 1, "unit_price": "9999"}])
        txns = client.get("/wallet/transactions", params={"merchant_group_id": world["group"]},
                          headers=auth(customer_token)).json()
        assert all(t["type"] != "spend" for t in txns["items"])


# --------------------------------------------------------------------------- #
# 4. Closed-loop containment
# --------------------------------------------------------------------------- #
class TestClosedLoop:
    def test_recharge_store_outside_group_forbidden(self, client, customer_token, admin_token, world):
        g2 = create_group(client, admin_token, "Brand B", "brand-b")
        foreign = create_store(client, admin_token, g2, "B-Store", "B1")
        r = recharge(client, customer_token, world["group"], "100", store_id=foreign)
        assert r.status_code == 403
        assert r.json()["code"] == "STORE_OUTSIDE_GROUP"

    def test_spend_in_foreign_group_without_wallet_fails(self, client, customer_token, admin_token, world):
        g2 = create_group(client, admin_token, "Brand B", "brand-b")
        s = create_store(client, admin_token, g2, "B-Store", "B1")
        recharge(client, customer_token, world["group"], "200")  # funds only in Brand A
        r = spend(client, customer_token, s, [{"name": "X", "quantity": 1, "unit_price": "10"}])
        assert r.status_code == 404
        assert r.json()["code"] == "WALLET_NOT_FOUND"

    def test_wallets_isolated_per_group(self, client, customer_token, admin_token, world):
        g2 = create_group(client, admin_token, "Brand B", "brand-b")
        recharge(client, customer_token, world["group"], "100")  # Brand A: 105
        recharge(client, customer_token, g2, "300")              # Brand B: 300 (no rules)
        a = client.get("/wallet/balance", params={"merchant_group_id": world["group"]},
                       headers=auth(customer_token)).json()
        b = client.get("/wallet/balance", params={"merchant_group_id": g2},
                       headers=auth(customer_token)).json()
        assert D(a["balance"]) == Decimal("105.00")
        assert D(b["balance"]) == Decimal("300.00")
        wallets = client.get("/wallet", headers=auth(customer_token)).json()
        assert len(wallets) == 2

    def test_no_cashout_or_p2p_endpoints_exist(self, client):
        spec = client.get("/openapi.json").json()
        paths = " ".join(spec["paths"].keys()).lower()
        for forbidden in ("transfer", "withdraw", "cashout", "cash-out", "payout", "send-money"):
            assert forbidden not in paths, f"closed-loop violation: '{forbidden}' endpoint exists"


# --------------------------------------------------------------------------- #
# 5. RBAC & auth
# --------------------------------------------------------------------------- #
class TestAuthz:
    def test_anonymous_blocked(self, client):
        assert client.get("/wallet").status_code == 401
        assert client.post("/wallet/recharge", json={}).status_code == 401

    def test_invalid_token(self, client):
        r = client.get("/wallet", headers=auth("not-a-real-token"))
        assert r.status_code == 401

    def test_customer_cannot_reach_admin(self, client, customer_token, world):
        for path in ("/admin/merchant-groups", "/admin/wallets", "/admin/transactions"):
            r = client.get(path, headers=auth(customer_token))
            assert r.status_code == 403, path
            assert r.json()["code"] == "ADMIN_REQUIRED"

    def test_customer_cannot_adjust_wallet(self, client, customer_token, world):
        u = me(client, customer_token)
        r = client.post("/admin/wallet/adjust", headers=auth(customer_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "100", "reason": "self-credit attempt"})
        assert r.status_code == 403


# --------------------------------------------------------------------------- #
# 6. Validation
# --------------------------------------------------------------------------- #
class TestValidation:
    def test_recharge_non_positive_rejected(self, client, customer_token, world):
        for amt in ("0", "-10"):
            r = recharge(client, customer_token, world["group"], amt)
            assert r.status_code == 422, amt

    def test_spend_empty_items_rejected(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "100")
        r = client.post("/wallet/spend", headers=auth(customer_token),
                        json={"store_id": world["s1"], "items": []})
        assert r.status_code == 422

    def test_spend_negative_price_rejected(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "100")
        r = spend(client, customer_token, world["s1"],
                  [{"name": "X", "quantity": 1, "unit_price": "-5"}])
        assert r.status_code == 422

    def test_duplicate_registration_conflict(self, client, customer_token):
        r = client.post("/auth/register", json={
            "email": "alice@example.com", "password": "whatever1", "full_name": "Imposter"})
        assert r.status_code == 409
        assert r.json()["code"] == "EMAIL_TAKEN"

    def test_duplicate_group_slug_conflict(self, client, admin_token, world):
        r = client.post("/admin/merchant-groups", headers=auth(admin_token),
                        json={"name": "Dup", "slug": "brand-a"})
        assert r.status_code == 409
        assert r.json()["code"] == "SLUG_TAKEN"

    def test_rule_store_must_belong_to_group(self, client, admin_token, world):
        g2 = create_group(client, admin_token, "Brand B", "brand-b")
        r = client.post("/admin/discount-rules", headers=auth(admin_token), json={
            "merchant_group_id": g2, "store_id": world["s1"],  # s1 belongs to Brand A
            "rule_type": "spend_discount", "name": "bad", "percent": "0.05", "min_amount": "0"})
        assert r.status_code == 422


# --------------------------------------------------------------------------- #
# 7. Admin wallet adjustments + audit
# --------------------------------------------------------------------------- #
class TestAdminAdjust:
    def test_credit(self, client, customer_token, admin_token, world):
        u = me(client, customer_token)
        recharge(client, customer_token, world["group"], "100")  # 105
        r = client.post("/admin/wallet/adjust", headers=auth(admin_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "25.50", "reason": "Goodwill"})
        assert r.status_code == 200
        assert D(r.json()["new_balance"]) == Decimal("130.50")

    def test_debit(self, client, customer_token, admin_token, world):
        u = me(client, customer_token)
        recharge(client, customer_token, world["group"], "100")  # 105
        r = client.post("/admin/wallet/adjust", headers=auth(admin_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "-5", "reason": "Correction"})
        assert D(r.json()["new_balance"]) == Decimal("100.00")

    def test_zero_rejected(self, client, customer_token, admin_token, world):
        u = me(client, customer_token)
        recharge(client, customer_token, world["group"], "100")
        r = client.post("/admin/wallet/adjust", headers=auth(admin_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "0", "reason": "noop"})
        assert r.status_code == 422

    def test_overdebit_to_negative_rejected(self, client, customer_token, admin_token, world):
        u = me(client, customer_token)
        recharge(client, customer_token, world["group"], "100")  # 105
        r = client.post("/admin/wallet/adjust", headers=auth(admin_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "-1000", "reason": "too much"})
        assert r.status_code == 422

    def test_adjustment_recorded_in_ledger(self, client, customer_token, admin_token, world):
        u = me(client, customer_token)
        recharge(client, customer_token, world["group"], "100")
        client.post("/admin/wallet/adjust", headers=auth(admin_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "10", "reason": "Audit me"})
        txns = client.get("/admin/transactions", headers=auth(admin_token),
                          params={"merchant_group_id": world["group"]}).json()
        adj = [t for t in txns if t["type"] == "adjustment"]
        assert adj and adj[0]["notes"] == "Audit me"


# --------------------------------------------------------------------------- #
# 8. Ledger invariant — balance always equals SUM(credit) - SUM(debit)
# --------------------------------------------------------------------------- #
class TestLedgerInvariant:
    def test_balance_matches_ledger_after_mixed_ops(self, client, customer_token, admin_token, world, engine):
        u = me(client, customer_token)
        recharge(client, customer_token, world["group"], "500")            # +550
        spend(client, customer_token, world["s1"],
              [{"name": "X", "quantity": 1, "unit_price": "100"}])         # -95
        spend(client, customer_token, world["s2"],
              [{"name": "Y", "quantity": 2, "unit_price": "20"}])          # -40
        client.post("/admin/wallet/adjust", headers=auth(admin_token), json={
            "user_id": u["id"], "merchant_group_id": world["group"],
            "amount": "-15.25", "reason": "fee"})                          # -15.25

        wallet = client.get("/wallet/balance", params={"merchant_group_id": world["group"]},
                            headers=auth(customer_token)).json()
        expected = Decimal("550.00") - Decimal("95.00") - Decimal("40.00") - Decimal("15.25")
        assert D(wallet["balance"]) == expected
        assert ledger_balance(engine, wallet["id"]) == expected

    def test_every_txn_balance_after_is_consistent(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "200")
        spend(client, customer_token, world["s1"],
              [{"name": "X", "quantity": 1, "unit_price": "30"}])
        txns = client.get("/wallet/transactions", params={"merchant_group_id": world["group"]},
                          headers=auth(customer_token)).json()["items"]
        # transactions come newest-first; replay oldest-first and check running balance
        running = Decimal("0.00")
        for t in reversed(txns):
            running += D(t["credit"]) - D(t["debit"])
            assert D(t["balance_after"]) == running


# --------------------------------------------------------------------------- #
# 9. Transaction history / pagination
# --------------------------------------------------------------------------- #
class TestPagination:
    def test_pagination_and_total(self, client, customer_token, world):
        for _ in range(5):
            recharge(client, customer_token, world["group"], "10")
        page1 = client.get("/wallet/transactions", headers=auth(customer_token),
                           params={"merchant_group_id": world["group"], "limit": 2, "offset": 0}).json()
        assert page1["total"] == 5
        assert len(page1["items"]) == 2
        page3 = client.get("/wallet/transactions", headers=auth(customer_token),
                           params={"merchant_group_id": world["group"], "limit": 2, "offset": 4}).json()
        assert len(page3["items"]) == 1

    def test_store_filter(self, client, customer_token, world):
        recharge(client, customer_token, world["group"], "200")
        spend(client, customer_token, world["s1"],
              [{"name": "X", "quantity": 1, "unit_price": "10"}])
        filtered = client.get("/wallet/transactions", headers=auth(customer_token),
                              params={"merchant_group_id": world["group"], "store_id": world["s1"]}).json()
        assert filtered["total"] == 1
        assert filtered["items"][0]["type"] == "spend"
