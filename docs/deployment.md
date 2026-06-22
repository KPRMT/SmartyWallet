# SmartyWallet — Deployment Guide

## 1. Docker Compose (recommended)

Prereqs: Docker + Docker Compose.

```bash
cp .env.example .env          # edit JWT_SECRET for anything non-local
docker compose up --build
```

Services:

| Service   | URL                          | Notes                                   |
|-----------|------------------------------|-----------------------------------------|
| db        | localhost:5432               | Postgres 16; applies `db/init.sql` once |
| backend   | http://localhost:8000        | Swagger at `/docs`; seeds on start      |
| frontend  | http://localhost:5173        | Nginx serving the built SPA             |

Startup order is handled by healthchecks (`backend` waits for `db`). On first boot
Postgres runs `db/init.sql`; the backend entrypoint then waits for the DB, runs the
**idempotent** seed (`python -m app.seed`), and launches uvicorn.

Tear down (keep data): `docker compose down`
Tear down (wipe data): `docker compose down -v`

## 2. Environment variables

| Variable                       | Used by   | Default (compose)                        | Purpose                          |
|--------------------------------|-----------|------------------------------------------|----------------------------------|
| `POSTGRES_USER/PASSWORD/DB`    | db        | `smarty` / `smarty` / `smartywallet`     | Postgres credentials             |
| `DATABASE_URL`                 | backend   | `postgresql+psycopg://…@db:5432/…`       | SQLAlchemy connection URL        |
| `JWT_SECRET`                   | backend   | `change-me-in-production`                | **Change in prod.** Signs JWTs   |
| `JWT_ALGORITHM`                | backend   | `HS256`                                  | JWT signing alg                  |
| `ACCESS_TOKEN_EXPIRE_MINUTES`  | backend   | `720`                                    | Token lifetime                   |
| `CORS_ORIGINS`                 | backend   | `http://localhost:5173`                  | Comma-separated allowed origins  |
| `SEED_ON_START`                | backend   | `true`                                   | Seed demo data on boot           |
| `SCHEMA_SQL_PATH`              | backend   | `/db/init.sql`                           | Where seed/tests find the schema |
| `VITE_API_BASE_URL`            | frontend  | `http://localhost:8000`                  | API base baked at build time     |

## 3. Local development (no Docker)

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Point at a local Postgres and create the database first:
#   createdb smartywallet
export DATABASE_URL=postgresql+psycopg://smarty:smarty@localhost:5432/smartywallet
export SCHEMA_SQL_PATH=../db/init.sql

python -m app.seed            # applies schema (idempotent) + demo data
uvicorn app.main:app --reload # http://localhost:8000/docs
```

**Frontend:**
```bash
cd frontend
npm install
echo "VITE_API_BASE_URL=http://localhost:8000" > .env
npm run dev                   # http://localhost:5173
```

## 4. Tests

```bash
cd backend
pytest                        # unit tests (discount engine) always run

# Integration tests need a throwaway Postgres database:
createdb smartywallet_test
export TEST_DATABASE_URL=postgresql+psycopg://smarty:smarty@localhost:5432/smartywallet_test
export SCHEMA_SQL_PATH=../db/init.sql
pytest                        # now the API flow tests run too (else they skip)
```

## 5. Production checklist

- [ ] Set a strong `JWT_SECRET` (e.g. `openssl rand -hex 32`) via your secrets manager.
- [ ] Set `SEED_ON_START=false`; create the real admin out-of-band.
- [ ] Run Postgres as a managed service with backups + PITR; never `down -v` prod.
- [ ] Put the API behind TLS (reverse proxy / load balancer); restrict `CORS_ORIGINS`.
- [ ] Run multiple uvicorn workers (e.g. `uvicorn … --workers 4`) or gunicorn+uvicorn.
- [ ] Add rate limiting on `/auth/*` and `/wallet/recharge`/`/wallet/spend`.
- [ ] Ship logs to a central sink; alert on `INSUFFICIENT_FUNDS` spikes and 5xx.
- [ ] Schema changes: introduce a migration tool (Alembic) before the first prod change;
      `init.sql` is intentionally additive/idempotent — never destructive.
