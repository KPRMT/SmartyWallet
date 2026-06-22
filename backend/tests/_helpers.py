"""Shared helpers for the integration / QA suite."""
from __future__ import annotations

from decimal import Decimal


def D(x) -> Decimal:
    """Parse an API money value to Decimal, robust to string OR float JSON encoding."""
    return Decimal(str(x))


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def make_admin(engine, email: str = "admin@example.com", password: str = "admin123") -> None:
    from sqlalchemy import text

    from app.core.security import hash_password

    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (email, password_hash, full_name, role) "
                "VALUES (:e, :p, :n, 'admin')"
            ),
            {"e": email, "p": hash_password(password), "n": "Admin"},
        )


def register(client, email: str, password: str = "pass1234", name: str = "User") -> str:
    r = client.post(
        "/auth/register", json={"email": email, "password": password, "full_name": name}
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def login(client, email: str, password: str) -> str:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def me(client, token: str) -> dict:
    r = client.get("/auth/me", headers=auth(token))
    assert r.status_code == 200, r.text
    return r.json()


def create_group(client, admin_token: str, name: str, slug: str) -> str:
    r = client.post(
        "/admin/merchant-groups",
        json={"name": name, "slug": slug},
        headers=auth(admin_token),
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def create_store(client, admin_token: str, group_id: str, name: str, code: str) -> str:
    r = client.post(
        "/admin/stores",
        json={"merchant_group_id": group_id, "name": name, "code": code},
        headers=auth(admin_token),
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def create_rule(
    client,
    admin_token: str,
    *,
    group_id: str,
    rule_type: str,
    name: str,
    percent: str,
    min_amount: str = "0",
    store_id: str | None = None,
    priority: int = 0,
) -> str:
    body = {
        "merchant_group_id": group_id,
        "rule_type": rule_type,
        "name": name,
        "percent": percent,
        "min_amount": min_amount,
        "priority": priority,
    }
    if store_id:
        body["store_id"] = store_id
    r = client.post("/admin/discount-rules", json=body, headers=auth(admin_token))
    assert r.status_code == 201, r.text
    return r.json()["id"]


def recharge(client, token: str, group_id: str, amount: str, store_id: str | None = None):
    body = {"merchant_group_id": group_id, "amount_paid": amount}
    if store_id:
        body["store_id"] = store_id
    return client.post("/wallet/recharge", json=body, headers=auth(token))


def spend(client, token: str, store_id: str, items: list[dict]):
    return client.post(
        "/wallet/spend", json={"store_id": store_id, "items": items}, headers=auth(token)
    )


def ledger_balance(engine, wallet_id: str) -> Decimal:
    """Recompute balance from the immutable ledger: SUM(credit) - SUM(debit)."""
    from sqlalchemy import text

    with engine.begin() as conn:
        row = conn.execute(
            text(
                "SELECT COALESCE(SUM(credit),0) - COALESCE(SUM(debit),0) "
                "FROM wallet_transactions WHERE wallet_id = :w"
            ),
            {"w": wallet_id},
        ).scalar_one()
    return Decimal(str(row))
