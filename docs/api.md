# SmartyWallet — API Reference

Base URL (dev): `http://localhost:8000`
Interactive docs (auto-generated OpenAPI): `http://localhost:8000/docs` ·
raw schema: `http://localhost:8000/openapi.json`

**Auth:** send `Authorization: Bearer <access_token>` on every protected route.
Tokens come from `/auth/register` or `/auth/login`.

**Money:** all amounts are decimal with 2 places, serialized as JSON strings
(e.g. `"105.00"`). Send them as numbers or strings; the API quantizes to 2 dp.

**Errors:** non-2xx responses are `{"code": "...", "message": "..."}`.
Common codes: `MISSING_TOKEN` (401), `INVALID_TOKEN` (401), `INVALID_CREDENTIALS`
(401), `ADMIN_REQUIRED` (403), `STORE_OUTSIDE_GROUP` (403), `WALLET_NOT_FOUND` (404),
`STORE_NOT_FOUND` (404), `GROUP_NOT_FOUND` (404), `EMAIL_TAKEN` (409),
`INSUFFICIENT_FUNDS` (422), `VALIDATION_ERROR` (422).

---

## Meta

### `GET /health`
→ `200 {"status":"ok","service":"SmartyWallet","version":"1.0.0"}`

---

## Auth

### `POST /auth/register`  → `201`
```json
{ "email": "alice@x.com", "password": "secret1", "full_name": "Alice" }
```
→ `TokenResponse`:
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": { "id": "uuid", "email": "alice@x.com", "full_name": "Alice",
            "role": "customer", "is_active": true }
}
```

### `POST /auth/login`  → `200`
```json
{ "email": "alice@x.com", "password": "secret1" }
```
→ `TokenResponse` (as above).

### `GET /auth/me`  *(auth)* → `200` `UserOut`

---

## Customer — Wallet

### `GET /wallet`  *(auth)*
List the caller's wallets (one per merchant group).
→ `[{ "id","user_id","merchant_group_id","balance","currency" }]`

### `GET /wallet/balance?merchant_group_id=<uuid>`  *(auth)*
→ a single `WalletOut`. `404 WALLET_NOT_FOUND` if none.

### `POST /wallet/recharge`  *(auth)*
```json
{ "merchant_group_id": "uuid", "store_id": "uuid|null",
  "amount_paid": "200.00", "reference": "optional" }
```
Creates the wallet if needed, applies recharge bonus, credits the wallet.
→
```json
{ "wallet_id":"uuid", "amount_paid":"200.00", "bonus_percent":"0.0500",
  "bonus_amount":"10.00", "wallet_credit":"210.00", "new_balance":"210.00",
  "transaction_id":"uuid" }
```
Errors: `GROUP_NOT_FOUND` (404), `STORE_OUTSIDE_GROUP` (403), `VALIDATION_ERROR` (422).

### `POST /wallet/spend`  *(auth)*
```json
{ "store_id": "uuid",
  "items": [ { "store_item_id":"uuid|null", "name":"Coffee",
               "quantity":2, "unit_price":"50.00" } ],
  "reference": "optional" }
```
Infers the merchant group from the store, applies the best spend discount, checks
funds, debits the wallet, and writes an order.
→
```json
{ "order_id":"uuid", "transaction_id":"uuid", "subtotal":"100.00",
  "discount_percent":"0.0500", "discount_amount":"5.00",
  "total_charged":"95.00", "new_balance":"115.00" }
```
Errors: `STORE_NOT_FOUND` (404), `WALLET_NOT_FOUND` (404), `INSUFFICIENT_FUNDS` (422).

### `GET /wallet/transactions?merchant_group_id=<uuid>&store_id=<uuid>&limit=50&offset=0`  *(auth)*
→
```json
{ "items": [ { "id","wallet_id","store_id","type","amount_paid","bonus_amount",
               "credit","debit","balance_after","reference","notes","created_at" } ],
  "total": 12, "limit": 50, "offset": 0 }
```

---

## Customer — Catalog (read-only, auth)

### `GET /catalog/merchant-groups` → `[MerchantGroupOut]`
### `GET /catalog/stores?merchant_group_id=<uuid>` → `[StoreOut]`
### `GET /catalog/stores/{store_id}/items` → `[{ "id","store_id","sku","name","price" }]`

---

## Admin  *(auth + role=admin; otherwise `403 ADMIN_REQUIRED`)*

### Merchant groups
- `POST /admin/merchant-groups` → `201`
  ```json
  { "name":"Brand A", "slug":"brand-a", "description":"optional" }
  ```
  Errors: `SLUG_TAKEN` (409).
- `GET /admin/merchant-groups` → `[MerchantGroupOut]`

### Stores
- `POST /admin/stores` → `201`
  ```json
  { "merchant_group_id":"uuid", "name":"Downtown", "code":"S1", "is_online":false }
  ```
- `GET /admin/stores?merchant_group_id=<uuid>` → `[StoreOut]`

### Discount rules
- `POST /admin/discount-rules` → `201`
  ```json
  { "merchant_group_id":"uuid", "store_id":"uuid|null",
    "rule_type":"recharge_bonus", "name":"5% >= $100",
    "min_amount":"100.00", "percent":"0.05", "priority":10, "is_active":true }
  ```
  `rule_type` ∈ `recharge_bonus | spend_discount`. `percent` is a fraction in `[0,1]`.
- `GET /admin/discount-rules?merchant_group_id=<uuid>&store_id=<uuid>` → `[DiscountRuleOut]`

### Wallet oversight
- `GET /admin/wallets?merchant_group_id=<uuid>&user_id=<uuid>` → `[AdminWalletOut]`
- `POST /admin/wallet/adjust` → `200`  (positive credits, negative debits; audited)
  ```json
  { "user_id":"uuid", "merchant_group_id":"uuid",
    "amount":"25.50", "reason":"Goodwill credit" }
  ```
  → `{ "wallet_id","amount","new_balance","transaction_id" }`.
  Errors: `WALLET_NOT_FOUND` (404), `NEGATIVE_BALANCE`/`VALIDATION_ERROR` (422).
- `GET /admin/transactions?merchant_group_id=<uuid>&store_id=<uuid>&limit=100&offset=0`
  → `[TransactionOut]`

---

A ready-to-import Postman collection is in
[postman_collection.json](postman_collection.json) — it chains register → login →
recharge → spend and captures the token automatically.
