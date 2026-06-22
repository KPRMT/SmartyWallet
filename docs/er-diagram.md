# SmartyWallet — Entity-Relationship Diagram

## Mermaid

```mermaid
erDiagram
    USERS ||--o{ WALLETS : owns
    USERS ||--o{ WALLET_TRANSACTIONS : initiates
    USERS ||--o{ ORDERS : places

    MERCHANT_GROUPS ||--o{ STORES : contains
    MERCHANT_GROUPS ||--o{ WALLETS : scopes
    MERCHANT_GROUPS ||--o{ DISCOUNT_RULES : defines

    STORES ||--o{ STORE_ITEMS : stocks
    STORES ||--o{ DISCOUNT_RULES : overrides
    STORES ||--o{ ORDERS : fulfills
    STORES ||--o{ WALLET_TRANSACTIONS : context

    WALLETS ||--o{ WALLET_TRANSACTIONS : ledger
    WALLET_TRANSACTIONS ||--o| ORDERS : settles
    ORDERS ||--o{ ORDER_ITEMS : lines
    STORE_ITEMS ||--o{ ORDER_ITEMS : referenced

    USERS {
        uuid id PK
        citext email UK
        text password_hash
        text full_name
        enum role "customer|admin"
        bool is_active
        bool is_deleted
    }
    MERCHANT_GROUPS {
        uuid id PK
        text name
        text slug UK
        text description
        bool is_active
    }
    STORES {
        uuid id PK
        uuid merchant_group_id FK
        text name
        text code "UK per group"
        bool is_online
        bool is_active
    }
    WALLETS {
        uuid id PK
        uuid user_id FK
        uuid merchant_group_id FK
        numeric balance "14,2 >= 0"
        char currency
    }
    DISCOUNT_RULES {
        uuid id PK
        uuid merchant_group_id FK
        uuid store_id FK "nullable"
        enum rule_type "recharge_bonus|spend_discount"
        numeric min_amount
        numeric percent "0..1"
        int priority
        bool is_active
    }
    STORE_ITEMS {
        uuid id PK
        uuid store_id FK
        text sku "UK per store"
        text name
        numeric price
    }
    WALLET_TRANSACTIONS {
        uuid id PK
        uuid wallet_id FK
        uuid user_id FK
        uuid store_id FK "nullable"
        enum type "recharge|spend|adjustment"
        numeric amount_paid
        numeric bonus_amount
        numeric credit
        numeric debit
        numeric balance_after
        text reference
        text notes
        timestamptz created_at
    }
    ORDERS {
        uuid id PK
        uuid user_id FK
        uuid store_id FK
        uuid wallet_transaction_id FK
        numeric subtotal
        numeric discount_amount
        numeric total_charged
        enum status "completed|reversed"
    }
    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        uuid store_item_id FK "nullable"
        text name
        int quantity
        numeric unit_price
        numeric line_total
    }
```

## Cardinality notes

- A **user** has at most **one wallet per merchant group**
  (`ux_wallets_user_group` partial unique index, `WHERE is_deleted = FALSE`).
- A **store** belongs to exactly one **merchant group**; `code` is unique within a group.
- A **discount rule** is always scoped to a group; `store_id IS NULL` means group-level,
  a set `store_id` means a store-level override/extension.
- **wallet_transactions** is append-only (the ledger). Each row records `balance_after`.
- An **order** references the debiting `wallet_transaction` and captures its line items.

## Integrity & safety

- All money columns are `NUMERIC(14,2)` with `CHECK (... >= 0)` where appropriate;
  `wallets.balance` has `CHECK (balance >= 0)`.
- `percent` is constrained to `[0, 1]`.
- Soft delete (`is_deleted`) on master tables; ledger/orders are never deleted.
- Audit columns (`created_at`, `updated_at`, `created_by`, `updated_by`) on master tables;
  `updated_at` maintained by a trigger.
- Indexes on every FK used for lookups: `user_id`, `merchant_group_id`, `store_id`,
  `wallet_id`, plus a composite `(merchant_group_id, rule_type, is_active)` for the
  discount-rule hot path.
```
