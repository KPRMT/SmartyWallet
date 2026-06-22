-- =============================================================================
-- SmartyWallet — PostgreSQL schema (idempotent, non-destructive)
-- Applied automatically by the postgres container on first boot.
-- No DROPs. Safe to re-run: every object uses IF NOT EXISTS.
-- Money is stored as exact NUMERIC(14,2). NEVER use float for money.
-- Soft delete via is_deleted. Audit via created_at/updated_at/created_by/updated_by.
-- =============================================================================

-- gen_random_uuid() is built into PostgreSQL core (>= 13), so no pgcrypto needed.
-- citext is a "trusted" extension: installable by the database owner (no superuser).
CREATE EXTENSION IF NOT EXISTS citext;     -- case-insensitive email

-- ---------------------------------------------------------------------------
-- Enumerated types (created defensively so re-runs do not error)
-- ---------------------------------------------------------------------------
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('customer', 'admin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE txn_type AS ENUM ('recharge', 'spend', 'adjustment');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE rule_type AS ENUM ('recharge_bonus', 'spend_discount');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE order_status AS ENUM ('completed', 'reversed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email          CITEXT      NOT NULL,
    password_hash  TEXT        NOT NULL,
    full_name      TEXT        NOT NULL,
    role           user_role   NOT NULL DEFAULT 'customer',
    is_active      BOOLEAN     NOT NULL DEFAULT TRUE,
    is_deleted     BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by     UUID,
    updated_by     UUID
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_users_email
    ON users (email) WHERE is_deleted = FALSE;

-- ---------------------------------------------------------------------------
-- merchant_groups  (the closed-loop ecosystem / brand)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS merchant_groups (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT        NOT NULL,
    slug        TEXT        NOT NULL,
    description TEXT,
    is_active   BOOLEAN     NOT NULL DEFAULT TRUE,
    is_deleted  BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by  UUID,
    updated_by  UUID
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_merchant_groups_slug
    ON merchant_groups (lower(slug)) WHERE is_deleted = FALSE;

-- ---------------------------------------------------------------------------
-- stores  (belong to exactly one merchant group)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stores (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    merchant_group_id UUID        NOT NULL REFERENCES merchant_groups(id),
    name              TEXT        NOT NULL,
    code              TEXT        NOT NULL,
    is_online         BOOLEAN     NOT NULL DEFAULT FALSE,
    is_active         BOOLEAN     NOT NULL DEFAULT TRUE,
    is_deleted        BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by        UUID,
    updated_by        UUID
);
CREATE INDEX IF NOT EXISTS ix_stores_merchant_group_id ON stores (merchant_group_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_stores_group_code
    ON stores (merchant_group_id, lower(code)) WHERE is_deleted = FALSE;

-- ---------------------------------------------------------------------------
-- wallets  (one wallet per user per merchant group)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS wallets (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID          NOT NULL REFERENCES users(id),
    merchant_group_id UUID          NOT NULL REFERENCES merchant_groups(id),
    balance           NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
    currency          CHAR(3)       NOT NULL DEFAULT 'USD',
    is_deleted        BOOLEAN       NOT NULL DEFAULT FALSE,
    created_at        TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ   NOT NULL DEFAULT now(),
    created_by        UUID,
    updated_by        UUID
);
CREATE INDEX IF NOT EXISTS ix_wallets_user_id ON wallets (user_id);
CREATE INDEX IF NOT EXISTS ix_wallets_merchant_group_id ON wallets (merchant_group_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_wallets_user_group
    ON wallets (user_id, merchant_group_id) WHERE is_deleted = FALSE;

-- ---------------------------------------------------------------------------
-- discount_rules  (group-level tiers + store-level overrides)
--   rule_type = recharge_bonus  -> applied at recharge time
--   rule_type = spend_discount  -> applied at spend time
--   store_id NULL -> applies to the whole group; store_id set -> store override
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS discount_rules (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    merchant_group_id UUID          NOT NULL REFERENCES merchant_groups(id),
    store_id          UUID          REFERENCES stores(id),
    rule_type         rule_type     NOT NULL,
    name              TEXT          NOT NULL,
    min_amount        NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (min_amount >= 0),
    percent           NUMERIC(6,4)  NOT NULL CHECK (percent >= 0 AND percent <= 1),
    priority          INTEGER       NOT NULL DEFAULT 0,
    is_active         BOOLEAN       NOT NULL DEFAULT TRUE,
    is_deleted        BOOLEAN       NOT NULL DEFAULT FALSE,
    created_at        TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ   NOT NULL DEFAULT now(),
    created_by        UUID,
    updated_by        UUID
);
CREATE INDEX IF NOT EXISTS ix_discount_rules_group ON discount_rules (merchant_group_id);
CREATE INDEX IF NOT EXISTS ix_discount_rules_store ON discount_rules (store_id);
CREATE INDEX IF NOT EXISTS ix_discount_rules_lookup
    ON discount_rules (merchant_group_id, rule_type, is_active);

-- ---------------------------------------------------------------------------
-- store_items  (catalog used for spend/checkout)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS store_items (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id    UUID          NOT NULL REFERENCES stores(id),
    sku         TEXT          NOT NULL,
    name        TEXT          NOT NULL,
    price       NUMERIC(14,2) NOT NULL CHECK (price >= 0),
    is_active   BOOLEAN       NOT NULL DEFAULT TRUE,
    is_deleted  BOOLEAN       NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    created_by  UUID,
    updated_by  UUID
);
CREATE INDEX IF NOT EXISTS ix_store_items_store_id ON store_items (store_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_store_items_store_sku
    ON store_items (store_id, lower(sku)) WHERE is_deleted = FALSE;

-- ---------------------------------------------------------------------------
-- wallet_transactions  (immutable ledger; one row per balance change)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS wallet_transactions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    wallet_id       UUID          NOT NULL REFERENCES wallets(id),
    user_id         UUID          NOT NULL REFERENCES users(id),
    store_id        UUID          REFERENCES stores(id),
    type            txn_type      NOT NULL,
    amount_paid     NUMERIC(14,2) NOT NULL DEFAULT 0,  -- cash tendered (recharge)
    bonus_amount    NUMERIC(14,2) NOT NULL DEFAULT 0,  -- bonus credited (recharge)
    credit          NUMERIC(14,2) NOT NULL DEFAULT 0,  -- value added to wallet
    debit           NUMERIC(14,2) NOT NULL DEFAULT 0,  -- value removed from wallet
    balance_after   NUMERIC(14,2) NOT NULL,
    reference       TEXT,
    notes           TEXT,
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT now(),
    created_by      UUID,
    CHECK (credit >= 0 AND debit >= 0)
);
CREATE INDEX IF NOT EXISTS ix_wtxn_wallet_id ON wallet_transactions (wallet_id);
CREATE INDEX IF NOT EXISTS ix_wtxn_user_id   ON wallet_transactions (user_id);
CREATE INDEX IF NOT EXISTS ix_wtxn_store_id  ON wallet_transactions (store_id);
CREATE INDEX IF NOT EXISTS ix_wtxn_created   ON wallet_transactions (created_at);

-- ---------------------------------------------------------------------------
-- orders  (spend results, linked to store + the debiting wallet transaction)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id               UUID          NOT NULL REFERENCES users(id),
    store_id              UUID          NOT NULL REFERENCES stores(id),
    wallet_transaction_id UUID          REFERENCES wallet_transactions(id),
    subtotal              NUMERIC(14,2) NOT NULL CHECK (subtotal >= 0),
    discount_amount       NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    total_charged         NUMERIC(14,2) NOT NULL CHECK (total_charged >= 0),
    status                order_status  NOT NULL DEFAULT 'completed',
    created_at            TIMESTAMPTZ   NOT NULL DEFAULT now(),
    created_by            UUID
);
CREATE INDEX IF NOT EXISTS ix_orders_user_id  ON orders (user_id);
CREATE INDEX IF NOT EXISTS ix_orders_store_id ON orders (store_id);

-- ---------------------------------------------------------------------------
-- order_items  (line items captured at spend time)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id      UUID          NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    store_item_id UUID          REFERENCES store_items(id),
    name          TEXT          NOT NULL,
    quantity      INTEGER       NOT NULL CHECK (quantity > 0),
    unit_price    NUMERIC(14,2) NOT NULL CHECK (unit_price >= 0),
    line_total    NUMERIC(14,2) NOT NULL CHECK (line_total >= 0)
);
CREATE INDEX IF NOT EXISTS ix_order_items_order_id ON order_items (order_id);

-- ---------------------------------------------------------------------------
-- updated_at trigger
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['users','merchant_groups','stores','wallets',
                             'discount_rules','store_items']
    LOOP
        EXECUTE format(
            'DROP TRIGGER IF EXISTS trg_%1$s_updated_at ON %1$s;
             CREATE TRIGGER trg_%1$s_updated_at BEFORE UPDATE ON %1$s
             FOR EACH ROW EXECUTE FUNCTION set_updated_at();', t);
    END LOOP;
END $$;
