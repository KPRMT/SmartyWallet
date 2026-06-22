# SmartyWallet — Architecture Overview

## 1. Goal

A **multi-store closed-loop prepaid wallet**. Customers prepay into a wallet tied to
a **merchant group**; the stored value is spendable across **any store in that group**
with recharge-time bonuses and spend-time discounts. The system is deliberately
constrained so it is **not** a general-purpose money transmitter.

## 2. High-level diagram

```
                         ┌──────────────────────────────┐
                         │        React SPA (Vite)       │
                         │  Customer portal · Admin portal│
                         └───────────────┬───────────────┘
                                         │  HTTPS / JWT bearer
                                         ▼
            ┌─────────────────────────────────────────────────────┐
            │                    FastAPI backend                   │
            │                                                      │
            │  api/        auth · wallet · catalog · admin routers │
            │   │          (HTTP, validation, authz guards)        │
            │   ▼                                                  │
            │  services/   AuthService · WalletService ·           │
            │   │          AdminService · discount_engine (pure)    │
            │   ▼                                                  │
            │  repositories/  User · Wallet · Txn · Order ·         │
            │   │             MerchantGroup · Store · DiscountRule  │
            │   ▼                                                  │
            │  models/     SQLAlchemy ORM  ──maps to──►  init.sql   │
            └───────────────────────┬─────────────────────────────┘
                                    │  SQLAlchemy (psycopg3)
                                    ▼
                       ┌────────────────────────────┐
                       │   PostgreSQL 16            │
                       │   NUMERIC(14,2) money      │
                       │   immutable txn ledger     │
                       └────────────────────────────┘
```

## 3. Layered (clean) architecture

Dependencies point **inward**; outer layers may import inner layers, never the reverse.

| Layer          | Responsibility                                              | Knows about        |
|----------------|-------------------------------------------------------------|--------------------|
| `api/`         | HTTP shape, request/response validation, authn/authz guards | services, schemas  |
| `services/`    | Business rules (recharge, spend, discount math, closed-loop)| repositories, models |
| `repositories/`| All DB access (queries, locking). No business rules.        | models             |
| `models/`      | ORM mapping to the SQL schema                               | database/Base      |
| `core/`        | Config, DB engine/session, security, errors, logging        | —                  |

The **discount engine** (`services/discount_engine.py`) is a set of **pure functions**
over rule lists — no DB, fully unit-testable, the single place money math lives.

## 4. Key design decisions

- **Exact money.** All amounts are `NUMERIC(14,2)` in PG and `Decimal` in Python.
  Bonus/discount math quantizes to 2 dp with `ROUND_HALF_UP`. No floats touch money.
- **Immutable ledger.** `wallet_transactions` is append-only; every balance change
  (recharge / spend / adjustment) writes one row carrying `balance_after`. The
  `wallets.balance` column is a cached running total, reconstructable from the ledger.
- **Atomic balance changes.** Recharge / spend / adjust take `SELECT … FOR UPDATE`
  on the wallet row, so concurrent operations on one wallet serialize correctly.
- **Closed-loop enforcement** lives in `WalletService`:
  - A wallet belongs to exactly one merchant group.
  - Recharge with a `store_id` outside the wallet's group → `STORE_OUTSIDE_GROUP` (403).
  - Spend infers the group from the store; if the customer has no wallet in that
    group, it fails — value cannot leave its ecosystem. No P2P, no cash-out, no
    external-merchant transfer endpoints exist by construction.
- **Schema is the source of truth.** `db/init.sql` owns DDL (native enums, partial
  unique indexes, checks, triggers). ORM models map onto it (`create_type=False`),
  they don't generate it. Local/test environments apply the same file via
  `core/schema.apply_schema`, so there is exactly one schema definition.
- **Stable error codes.** Domain errors carry a machine-readable `code`
  (`INSUFFICIENT_FUNDS`, `STORE_OUTSIDE_GROUP`, `EMAIL_TAKEN`, …) surfaced as
  `{code, message}` with the right HTTP status.

## 5. Discount model

Two rule types on `discount_rules`, both scoped to a group, optionally to a store:

- **`recharge_bonus`** (applied at recharge): best applicable **group tier**
  (highest percent whose `min_amount ≤ amount_paid`) **plus** best applicable
  **store override** — store bonus *stacks on top of* the group tier.
- **`spend_discount`** (applied at spend): the **most specific** applicable rule wins —
  a store-level rule overrides the group-level rule; discounts do **not** stack.

## 6. Request lifecycle (recharge example)

1. `POST /wallet/recharge` → `wallet_router.recharge`
2. `get_current_user` validates JWT, loads the user.
3. `WalletService.recharge`: ensures the wallet exists, locks its row, validates any
   `store_id` is in-group, loads active `recharge_bonus` rules.
4. `discount_engine.quote_recharge` computes bonus + credit (pure).
5. Service updates `wallet.balance`, appends a `wallet_transactions` row.
6. `get_db` dependency commits the transaction; response returns the quote + new balance.

See [er-diagram.md](er-diagram.md) for the data model and [api.md](api.md) for the
full endpoint reference.
