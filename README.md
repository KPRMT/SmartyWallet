# SmartyWallet — Multi‑Store Closed‑Loop Prepaid Wallet

SmartyWallet is a **closed‑loop prepaid wallet** for a single merchant ecosystem.
Customers prepay (recharge) money into a wallet tied to a **merchant group**, earn
**recharge bonuses**, and spend the balance across **any store in that group**
(in‑store or online) with optional **spend‑time discounts**.

> Closed‑loop by design: no P2P transfers, no cash‑out to bank, no external
> merchant payments, no crypto conversion. Stored value is usable only within the
> merchant group's own stores — engineered to avoid money‑transmitter classification.

## Stack

| Layer    | Tech                                             |
|----------|--------------------------------------------------|
| Frontend | React 18 + Vite + Tailwind CSS                   |
| Backend  | FastAPI + SQLAlchemy 2.0 + Pydantic v2           |
| Database | PostgreSQL 16 (exact `NUMERIC(14,2)` money)      |
| Auth     | JWT (bearer) + bcrypt password hashing           |
| Infra    | Docker + docker‑compose                          |

## Architecture

Clean layering, dependencies point inward:

```
API router  ->  Service (business logic)  ->  Repository (DB access)  ->  Model
   (HTTP)         (discount engine,             (SQLAlchemy queries)      (tables)
                   recharge/spend rules)
```

See [docs/architecture.md](docs/architecture.md) and [docs/er-diagram.md](docs/er-diagram.md).

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
# Backend:  http://localhost:8000  (Swagger: http://localhost:8000/docs)
# Frontend: http://localhost:5173
```

The backend container runs DB migrations (the SQL in `db/init.sql` is applied by
Postgres on first boot) and seeds demo data via `python -m app.seed`.

## Local development (backend)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg://smarty:smarty@localhost:5432/smartywallet
uvicorn app.main:app --reload
pytest                # run the test suite
```

## Demo logins (after seeding)

| Role     | Email                    | Password   | Demo state                          |
|----------|--------------------------|------------|-------------------------------------|
| Admin    | `admin@smartywallet.app` | `admin123` | manages groups/stores/rules/wallets |
| Customer | `alice@smartywallet.app` | `alice123` | $195.75 — recharge + spend history  |
| Customer | `bob@smartywallet.app`   | `bob123`   | $540.00 — recharged $500 at Store #2 |
| Customer | `carol@smartywallet.app` | `carol123` | $105.00 — one recharge, no spend yet |

## Repository layout

```
backend/    FastAPI app (core, models, schemas, repositories, services, api), tests, seed
frontend/   React + Vite + Tailwind SPA (customer + admin portals)
db/         init.sql schema applied by Postgres on first boot
docs/        architecture, ER diagram, API reference, deployment, postman collection
```

## Next steps

See [docs/next-steps.md](docs/next-steps.md) — store‑policy DSL, loyalty/points layer,
idempotency keys for recharge/spend, and webhook notifications.
