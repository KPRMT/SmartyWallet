# SmartyWallet — Compliance Guide (Closed-Loop Stored Value)

> **Not legal advice.** This maps the common regulatory framework for a
> **Starbucks-style closed-loop prepaid / digital wallet** to what the codebase
> enforces today and what to add before going live. Engage a fintech attorney and
> (where card funding is involved) your payment processor's compliance team before
> launch. Requirements vary by **US state** and by **country**.

## The model you're building

Customers preload money onto a branded wallet/card and spend it **only** at your
own stores (one merchant ecosystem). This is **closed-loop stored value** — the
same legal category as Starbucks Cards, gift cards, and store credit. It is
deliberately *not* a general-purpose payment instrument, which is what keeps it out
of the heaviest "money transmitter" regime.

The cardinal rule that preserves the closed-loop posture: **value can only ever be
redeemed for your goods/services.** No P2P transfer, no cash-out to a bank, no
paying other merchants, no crypto conversion. SmartyWallet enforces this in code.

---

## 1. Money transmission (the big one)

| Topic | Rule of thumb | In SmartyWallet |
|---|---|---|
| **State Money Transmitter Licenses (MTL)** | Closed-loop, single-merchant stored value is **exempt** in most states (it's not "money transmission"). Open-loop / multi-merchant / cash-out generally is **not** exempt. | ✅ No transfer/withdraw/payout endpoints exist (asserted by a test). Wallet is bound to one merchant group. |
| **FinCEN MSB / "prepaid access" (31 CFR 1010.100(ff))** | **Closed-loop prepaid access is exempt** from the provider/seller-of-prepaid-access rules **if** max value ≤ **$2,000** and it can't be used cross-border, withdrawn as cash, or transferred person-to-person. | ⚠️ Add a **per-wallet max-balance cap (≤ $2,000)** to stay inside the exemption. *(Roadmap below.)* |

**Action:** keep funding domestic, no cash-out, no P2P, and cap stored value. If you
ever add open-loop features you change regulatory category entirely.

## 2. Gift-card / stored-value consumer law

| Topic | Rule of thumb | In SmartyWallet |
|---|---|---|
| **Federal CARD Act (EFTA/Reg E gift-card rules)** | Funds can't expire for **≥ 5 years**; dormancy/service fees heavily restricted and must be disclosed. | ⚠️ Add configurable **expiration policy (default: no expiration)** + clear disclosures. |
| **State small-balance cash redemption** | Several states (e.g. CA, where balance < $10) require **cash refund on request**. | ⚠️ Add a **state-aware small-balance refund** flow (still closed-loop — it's returning the customer's own money). |
| **Unclaimed property / escheatment** | Unredeemed balances may **escheat to the state** after a dormancy period (varies widely). | ⚠️ Track **dormancy** (last-activity date) and produce escheatment reports. |

## 3. Purchased value vs. promotional (bonus) value — important design note

Your recharge **bonus** is *promotional* credit, legally distinct from money the
customer paid. Refund, escheatment, and revenue rules usually apply only to
**purchased** value, not promo. Today SmartyWallet folds the bonus into one
`balance`. **Recommendation:** track **purchased vs. promotional** sub-balances
separately so refunds/escheat touch only purchased funds and you can expire promo
value independently. *(Roadmap below.)*

## 4. CFPB Prepaid Account Rule (Reg E, 2019)

Loyalty and closed-loop **gift cards are generally exempt**. But if you add
reloadable, bank/ACH-linked, or open-loop features, you can cross into "prepaid
account" territory — triggering short/long-form disclosures, error-resolution, and
limited-liability obligations. **Stay on the closed-loop side of this line knowingly.**

## 5. Payments, PCI DSS & AML

- **PCI DSS:** never store raw card numbers. Fund recharges through a tokenizing PSP
  (Stripe/Adyen/Braintree) so you remain **SAQ-A**. SmartyWallet stores *no* card
  data — `amount_paid` is the post-capture amount. Wire the PSP webhook before launch.
- **AML/BSA & OFAC:** low-value closed-loop programs usually aren't MSBs, so full
  AML programs aren't required — but implement **velocity limits**, **fraud
  monitoring**, and **OFAC sanctions screening** at onboarding as best practice
  (and required once card funding is involved).

## 6. Accounting, tax & revenue recognition

- **Deferred revenue / float:** outstanding wallet balances are a **liability**, not
  revenue, until redeemed (ASC 606). Track the float; report it.
- **Breakage:** recognize unredeemed value per ASC 606 (proportional method).
- **Sales tax:** recognized at **redemption (spend)**, not at load. A recharge is
  generally **not** a taxable event. Add tax calculation at spend time for live use.

## 7. Data privacy & security

- **GDPR (EU) / CCPA-CPRA (California):** privacy notice, data-subject access &
  **deletion**, breach notification, data-retention limits.
- **Security:** encrypt PII at rest and TLS in transit; least-privilege DB role
  (the app runs as a non-superuser role); **immutable audit ledger** (already present);
  strong secrets management (rotate `JWT_SECRET`).
- **Terms acceptance:** capture T&C/privacy-policy acceptance at registration
  (version + timestamp).

---

## What the codebase already gives you

- ✅ **Closed-loop containment** enforced in `WalletService` and proven by tests
  (no out-of-group spend, no foreign-store recharge, per-group wallet isolation,
  and an OpenAPI assertion that no transfer/withdraw/cashout endpoint exists).
- ✅ **Immutable, auditable ledger** (`wallet_transactions`, append-only,
  `balance_after` per row, `created_by`) — the basis for float/escheat/tax reporting.
- ✅ **Exact money** (`NUMERIC(14,2)` / `Decimal`, `ROUND_HALF_UP`) — no float drift,
  verified by the QA suite.
- ✅ **Least-privilege DB**, RBAC (admin vs customer), non-negative balance invariant.
- ✅ **No card data stored** — PCI surface minimized by design.

## Compliance roadmap (concrete code changes)

These are implementable now; say the word and I'll build any of them with tests:

1. **Per-wallet max-balance cap** (env/group-config, default $2,000) — keeps the
   FinCEN closed-loop exemption. Reject recharges that exceed it.
2. **Purchased vs. promotional sub-balances** — split `balance` into
   `purchased_balance` + `promo_balance`; spend draws promo first (or per policy);
   refunds/escheat touch only purchased.
3. **Expiration & dormancy** — configurable policy (default none / ≥5yr), `last_activity_at`,
   dormancy reports; promo-only expiration.
4. **State-aware small-balance cash refund** flow (audited, still closed-loop).
5. **Float / liability + breakage report** (admin) — outstanding balance by group/store.
6. **Sales-tax at redemption** — tax lines on spend/orders.
7. **PSP-funded recharge** with idempotency keys + webhook confirmation (replaces
   trusted `amount_paid`).
8. **Privacy:** data-export + deletion endpoints, T&C acceptance capture, OFAC
   screening + velocity limits at onboarding.

See [next-steps.md](next-steps.md) for the non-compliance roadmap (store-policy DSL,
loyalty/points, observability).
