"""Test fixtures.

Integration tests need a real Postgres (native enums, UUID, SELECT FOR UPDATE).
Set TEST_DATABASE_URL to point at a throwaway database. If it is unset or the
server is unreachable, the integration tests are skipped (unit tests still run).
"""
from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

TEST_DB_URL = os.environ.get("TEST_DATABASE_URL")

_TABLES = [
    "order_items", "orders", "wallet_transactions", "store_items",
    "discount_rules", "wallets", "stores", "merchant_groups", "users",
]


def _reachable(url: str) -> bool:
    try:
        eng = create_engine(url)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        eng.dispose()
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def db_url() -> str:
    if not TEST_DB_URL or not _reachable(TEST_DB_URL):
        pytest.skip("TEST_DATABASE_URL not set or Postgres unreachable")
    return TEST_DB_URL


@pytest.fixture(scope="session")
def engine(db_url):
    from app.core.schema import apply_schema

    eng = create_engine(db_url, pool_pre_ping=True)
    apply_schema(eng)
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def _clean(request):
    """Truncate all tables before each test that actually uses the DB.

    Pure unit tests request neither ``engine`` nor ``client`` and are left alone.
    """
    needs_db = {"engine", "client"} & set(request.fixturenames)
    if not needs_db:
        yield
        return
    engine = request.getfixturevalue("engine")
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {', '.join(_TABLES)} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def client(engine, monkeypatch):
    """FastAPI TestClient wired to the test engine."""
    from fastapi.testclient import TestClient

    from app.core import database
    from app.main import app

    TestingSession = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )

    def override_get_db():
        db = TestingSession()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[database.get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
