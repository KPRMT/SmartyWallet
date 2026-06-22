# SmartyWallet — Next Steps / Enhancements

Roadmap items that build on the current closed-loop core without breaking it.

## 1. Idempotency keys (recharge & spend)
Accept an `Idempotency-Key` header; persist `(key, response)` so a retried recharge or
spend can't double-credit/double-charge. Critical once a real payment gateway funds
recharges. Add a `idempotency_keys` table keyed by `(user_id, key)`.

## 2. Payment-gateway integration for recharge
Today `amount_paid` is trusted. In production, recharge should be a two-phase flow:
create a pending recharge → confirm via a Stripe/Adyen webhook → then credit the wallet
inside the same DB transaction as marking the payment captured.

## 3. Store-policy DSL (declarative rules)
Replace/augment the row-based `discount_rules` with a small declarative policy, e.g.:

```yaml
store: S2
recharge:
  - when: amount >= 100  then: bonus 2%
  - when: amount >= 500  then: bonus 5%
spend:
  - when: cart.subtotal >= 50 and weekday in [SAT, SUN]  then: discount 10%
  - when: item.category == "bakery"                      then: discount 15%
```

Compile the DSL to the same `RechargeQuote`/`SpendQuote` the engine already returns, so
the API contract is unchanged. Add validation + a dry-run "explain" endpoint.

## 4. Loyalty / points layer
A parallel non-cash `points` ledger earned on spend (e.g. 1 pt per $1), redeemable for
discount rules. Keep it **separate** from wallet balance so closed-loop money semantics
stay clean. New tables: `point_accounts`, `point_transactions`, `point_redemptions`.

## 5. Reversals / refunds
A `reverse_order` admin action that writes a compensating `wallet_transaction` (credit)
and flips the order to `reversed` — never mutate or delete ledger rows.

## 6. Statements & reporting
Materialized views for store-wise and group-wise revenue, daily wallet float
(outstanding liability), and breakage. Expose CSV export on the admin reports page.

## 7. Multi-currency
`wallets.currency` already exists. Add per-group currency config and forbid cross-currency
spend. (Still no FX conversion — that would break the closed-loop / non-transmitter posture.)

## 8. Security hardening
- Refresh tokens + short-lived access tokens; token revocation list.
- Rate limiting + lockout on `/auth/login`.
- Audit log table for all admin actions (who/what/when/before/after).
- Field-level PII encryption if regulation requires it.

## 9. Migrations
Adopt Alembic for forward-only schema evolution once the schema starts changing in prod.
`db/init.sql` remains the bootstrap baseline.

## 10. Observability
OpenTelemetry traces across api → service → repo, Prometheus metrics
(recharge volume, spend volume, average bonus %, insufficient-funds rate), and
dashboards on wallet float / liability.
