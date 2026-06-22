#!/usr/bin/env bash
set -euo pipefail

echo "Waiting for database ..."
python - <<'PY'
import os, time
from sqlalchemy import create_engine, text

url = os.environ["DATABASE_URL"]
for attempt in range(60):
    try:
        eng = create_engine(url)
        with eng.connect() as c:
            c.execute(text("SELECT 1"))
        print("Database is ready.")
        break
    except Exception as exc:
        print(f"  db not ready ({attempt+1}/60): {exc}")
        time.sleep(2)
else:
    raise SystemExit("Database never became ready")
PY

# apply_schema is idempotent; seed is idempotent. Both safe even if Postgres
# already ran db/init.sql via its init hook.
if [ "${SEED_ON_START:-true}" = "true" ]; then
    echo "Seeding demo data ..."
    python -m app.seed
fi

echo "Starting API ..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
