"""
Concurrency & atomicity QA — the row-locking guarantees that matter in production.

These run real parallel HTTP requests against the same wallet to prove:
  * no double-spend (overspend under race),
  * no lost updates (concurrent recharges all apply),
  * the wallet balance never goes negative,
  * the ledger stays consistent with the balance.

Requires PostgreSQL (SELECT ... FOR UPDATE). Skipped without TEST_DATABASE_URL.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from tests._helpers import (
    D,
    auth,
    create_group,
    create_store,
    ledger_balance,
    login,
    make_admin,
    recharge,
    register,
    spend,
)


@pytest.fixture
def admin_token(client, engine) -> str:
    make_admin(engine)
    return login(client, "admin@example.com", "admin123")


@pytest.fixture
def customer_token(client) -> str:
    return register(client, "bob@example.com", "bob12345", "Bob")


@pytest.fixture
def store(client, admin_token):
    g = create_group(client, admin_token, "ConcCo", "concco")  # no discount rules
    s = create_store(client, admin_token, g, "Main", "M1")
    return {"group": g, "store": s}


def _balance(client, token, group) -> Decimal:
    r = client.get("/wallet/balance", params={"merchant_group_id": group}, headers=auth(token))
    return D(r.json()["balance"])


def test_no_overspend_under_race(client, customer_token, store, engine):
    """Balance 100, two concurrent spends of 60 → exactly one succeeds, balance = 40."""
    recharge(client, customer_token, store["group"], "100")  # pre-create + fund wallet

    def do_spend():
        return spend(client, customer_token, store["store"],
                     [{"name": "Item", "quantity": 1, "unit_price": "60"}]).status_code

    with ThreadPoolExecutor(max_workers=2) as ex:
        codes = list(ex.map(lambda _: do_spend(), range(2)))

    assert sorted(codes) == [200, 422]                      # one ok, one insufficient
    assert _balance(client, customer_token, store["group"]) == Decimal("40.00")


def test_many_concurrent_spends_exactly_affordable_succeed(client, customer_token, store):
    """Balance 50, ten concurrent spends of 10 → exactly 5 succeed, balance = 0."""
    recharge(client, customer_token, store["group"], "50")

    def do_spend(_):
        return spend(client, customer_token, store["store"],
                     [{"name": "X", "quantity": 1, "unit_price": "10"}]).status_code

    with ThreadPoolExecutor(max_workers=10) as ex:
        codes = list(ex.map(do_spend, range(10)))

    assert codes.count(200) == 5
    assert codes.count(422) == 5
    assert _balance(client, customer_token, store["group"]) == Decimal("0.00")


def test_concurrent_recharges_no_lost_update(client, customer_token, store, engine):
    """Pre-create wallet, then 20 concurrent recharges of 7.50 → all apply exactly."""
    recharge(client, customer_token, store["group"], "1")  # wallet now exists, balance 1.00

    def do_recharge(_):
        return recharge(client, customer_token, store["group"], "7.50").status_code

    with ThreadPoolExecutor(max_workers=8) as ex:
        codes = list(ex.map(do_recharge, range(20)))

    assert all(c == 200 for c in codes)
    expected = Decimal("1.00") + Decimal("7.50") * 20            # 151.00
    bal = _balance(client, customer_token, store["group"])
    assert bal == expected

    wallets = client.get("/wallet", headers=auth(customer_token)).json()
    wid = wallets[0]["id"]
    assert ledger_balance(engine, wid) == expected              # ledger agrees


def test_balance_never_negative_under_mixed_load(client, customer_token, store):
    """Mixed concurrent spends never drive the balance below zero."""
    recharge(client, customer_token, store["group"], "30")

    def do_spend(_):
        return spend(client, customer_token, store["store"],
                     [{"name": "X", "quantity": 1, "unit_price": "10"}]).status_code

    with ThreadPoolExecutor(max_workers=12) as ex:
        list(ex.map(do_spend, range(12)))

    assert _balance(client, customer_token, store["group"]) >= Decimal("0.00")
