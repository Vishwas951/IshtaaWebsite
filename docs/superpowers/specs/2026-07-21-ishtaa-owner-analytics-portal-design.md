# Ishtaa Owner Analytics Portal — Design Doc

**Status:** Draft for review — **v2** (revised after external review)
**Date:** 2026-07-21
**Author:** Vishwas + Claude (brainstorming session)
**Scope of this doc:** North-star design for the platform, reframed around *trustworthy numbers first*. Early phases are detailed to build-ready depth; later capabilities are roadmap-level and each gets its own spec before being built.

> **Guiding test for the whole project:** if the first version cannot reliably answer *"What were yesterday's net sales, and does that reconcile exactly with Warely?"*, no fancier feature is worth building — it would only make unreliable data look impressive. Every phase is ordered to protect this.

---

## 1. Summary

A private, authenticated web portal on the Ishtaa domain giving the owner(s) analytics over the restaurant's **own, independently-stored, reconciled** operational data — starting with POS sales and growing only as trustworthy data sources connect. It **assists**; it is not a licensed accountant or tax advisor, and it does not file anything.

The design deliberately favours **trust over flexibility**: deterministic, reconciled metrics come first; a natural-language layer is added later and is constrained to a vetted metric catalogue, never free-form SQL.

## 2. Goals

- Own and reconcile the raw POS data so analysis isn't capped by the POS's stock reports.
- A small set of **trusted, reconciled KPIs** on a fast mobile dashboard, with export.
- Later: a natural-language "ask" that produces charts from a **catalogue of approved metrics**, with rich citations.
- Later: menu engineering (once item costs exist) and demand forecasting (once history exists and backtests pass).
- Cheap MVP (~$0–5/month), open-weight models on free tiers, no self-hosted GPU.
- Security and data handling appropriate to sensitive business/employee data.

## 3. Non-goals (explicitly out of scope now)

- **No free-form / arbitrary text-to-SQL.** The NL layer emits validated query-plans over a catalogue (see §8).
- **No payroll engine and no accounting engine.** Payroll (EPF/SOCSO/EIS/PCB) and financial statements (P&L/cash-flow/balance-sheet) are **set aside for now** — not built, not scoped, revisited later (most likely via integration with established Malaysian software, decision deferred).
- **No nightly batch/Python system in the MVP** — added only when forecasting earns it.
- No OCR/document ingestion or generative/draggable boards in the MVP (they arrive with later phases).
- No Tableau-style drag-and-drop chart builder, ever.
- No real-time streaming (periodic refresh suffices).
- No multi-tenant SaaS. No multi-outlet UI yet (schema is outlet-aware so it's cheap to add later).
- No sidebar section for a capability whose data we don't yet have.

## 4. Core principles

### 4.1 Reliable, reconciled numbers before anything clever
Trust is the product. A dashboard of six correct KPIs beats a hundred impressive-but-unverified charts.

### 4.2 Data-driven sidebar
A capability earns a sidebar slot only once its (trustworthy) data exists. The nesting pattern and schema accommodate future sections, so *adding* one later is cheap; we don't *build* empty ones now.

### 4.3 The system's "memory" is explicit stored state, never model self-training
The model does not learn from chat or retrain itself. What the system "knows about how you work" lives in stored, versioned, auditable state (config, templates, metric catalogue) it re-reads every time. Edits happen through confirm-before-commit writes with effective dates and an audit trail.

### 4.4 The LLM interprets; deterministic code and the database compute
The model turns a request into a **validated query-plan** and writes captions. It never authors executable SQL and never computes numbers.

### 4.5 Reconciliation is the correctness guarantee
"The database does the maths" prevents arithmetic mistakes but not *semantic* ones. Every ingestion period is reconciled against Warely totals (see §9). Un-reconciled data is flagged, not shown as trusted.

### 4.6 Records are append-only; retention is real
Source transactions and any regulated records are append-only; corrections are reversals/superseding entries, never edits or deletes. Malaysian tax records require ~7-year retention. The 14-day restorable bin applies **only to UI artifacts** (tiles, presets), not records.

### 4.7 Confirm-before-commit (global)
Any write that changes stored data passes explicit confirmation. Destructive UI actions require a typed phrase + go to the 14-day bin. Consequential writes (config/template changes) show exactly what will change. Reads are never gated.

### 4.8 Assist, don't advise
Any exported figure is a reviewable draft. The portal is not a licensed accountant or tax advisor.

## 5. Architecture (Cloudflare-native serverless)

Chosen over a VPS to avoid the owner inheriting patching, monitoring, backups, TLS, and DB administration.

```
                   ┌──────────────────────────────────────────────┐
 Warely POS API ──▶│ Cron Worker (ingest) ─▶ raw event store (D1)  │
 (read-only)       │                              │               │
                   │                    reconcile & build canonical│
                   │                              ▼               │
                   │   Worker API ◀── canonical + summary (D1)     │
   Owner ─────────▶│   Pages portal (behind Access + JWT check)    │
 (mobile/desktop)  │        │                                     │
                   │        └─▶ Workers AI (query-plan + captions) │  ← later phase
                   │   R2: long-term D1 backups; uploads (later)   │
                   └──────────────────────────────────────────────┘
   (A nightly GitHub Actions Python job is added ONLY when forecasting
    needs it — not part of the MVP.)
```

- **Ingest** — Cloudflare Cron → Worker calls Warely (read-only → no Warely fees) → writes **immutable source events** to D1.
- **Reconcile & canonicalise** — build canonical tables from the event store; run per-period reconciliation (§9) before data is marked trusted.
- **Warehouse (D1)** — free tier currently ≈ 500 MB/database, 5M row-reads/day, 100k row-writes/day — ample for an indexed single-outlet MVP. Long-term retention via scheduled **D1 → R2 export** (D1 Time Travel is only 7/30 days — not a backup).
- **Portal (Pages)** — mobile-first SPA behind **Cloudflare Access**; the Worker API **validates the Access JWT** (signature, issuer, audience, expiry) on every request.
- **Workers AI** — open-weight model for the query-plan + captions (later phase). Free tier ≈ 10k neurons/day, then paid.

## 6. Data model

Every fact carries `outlet_id` (single value now; multi-outlet later, no repaint). **Money stored as integer sen, never floating point.** Time is explicit `Asia/Kuala_Lumpur` with a defined **business-day cutoff**; overnight-order handling is specified.

- **Source event store (append-only, immutable):** every order/line/payment as received, with `source_id`, `version`/content hash, `status` (open/closed/void/refunded/corrected), `outlet_id`, source timestamp, ingest timestamp. Orders can be reopened, voided, partially refunded, or moved across business dates — so we keep the history, not just a deduped latest row.
- **Canonical tables (derived):** clean, indexed sales/line-item/payment tables built from the event store, for querying.
- **Summary tables:** period aggregates and (later) menu-engineering/forecast outputs.
- **Metric catalogue (config):** the 15–25 approved metrics with definitions + versions (see §8).
- **Config (effective-dated, versioned):** item costs, saved templates/presets, catalogue versions — with audit links.
- **Audit log (immutable / separately protected):** who changed what, when, old→new.
- **UI-artifact bin:** soft-deleted tiles/presets, 14-day restorable, then purged. (Records never go here.)

## 7. Reconciliation (§4.5 in practice)

Each ingestion period is checked against Warely's own totals before being trusted, at minimum: order count, gross sales, discounts, voids, refunds, taxes, service charge, payment totals, net sales. Mismatches are surfaced with a status (`reconciled` / `discrepancy`) shown in every citation. Metric definitions state exactly how refunds, voids, taxes, and service charge are treated (gross vs. net).

## 8. Natural-language layer — query-plans, not SQL (later phase)

The model does **not** write SQL. It emits a constrained JSON **query-plan**:

```json
{ "metric": "net_sales", "group_by": "day",
  "filters": { "date_from": "2026-08-01", "date_to": "2026-08-31", "daypart": "lunch" },
  "chart": "line" }
```

The server validates the plan against the **semantic catalogue** (15–25 approved metrics with defined joins/relationships) and compiles the SQL itself. This makes answers *trustworthy*, not merely syntactically valid. Constraints:

- NL access is limited to **sales analytics only** — never payroll, employee PII, uploaded receipts, or raw financial records.
- **Citations** show: metric definition + version, filters + date range, data freshness, refund/tax treatment, source system, and reconciliation status — not raw SQL.
- The catalogue grows over time; the honest UX promise is *"ask anything within a growing library of trusted metrics,"* not "ask anything."

The generative-tile board, tile-zoom modal, and "Ask-this-tile" context hand-off (WhatsApp-reply style) live here, built from catalogue metrics.

## 9. Security & auth

- **Cloudflare Access** with individual **Google accounts + enforced MFA** (not email OTP alone). The Worker **validates the Access JWT on every request** — Access in front of a Worker does not remove this.
- **Role-based authorization** even for a handful of users; short sessions with prompt revocation.
- **CSRF** protection on writes; strict **CORS** and **CSP**; **rate limiting**.
- **Narrow machine credentials** for the ingestion job (no broad Cloudflare API keys); ingestion writes via a narrow authenticated endpoint.
- **Immutable / separately-protected audit** records.
- **R2** upload size/type limits and safe download handling (later, when uploads exist).
- **No payroll or sensitive drafts in `localStorage`** — draft persistence applies only to the non-sensitive NL sales box.
- Secrets never in git; repo private; `.gitignore`/`.assetsignore` enforced (note: the public site must never serve `.git` or secret files).
- **Malaysian PDPA** obligations apply to any employee data (security, retention, accuracy, access, disclosure) — designed for before such data is introduced.

## 10. Models & algorithms

- **Sales KPIs / analytics** — SQL over canonical tables via the catalogue. No ML.
- **Menu engineering** — popularity × margin quadrants. Needs item costs → **after** cost entry (Phase 3), not before.
- **Demand forecasting** — only after enough history and **backtesting against simple weekday/daypart baselines**. Two–three months supports weekday baselines, *not* trustworthy seasonal forecasting through opening effects, holidays, Ramadan, promos, or menu changes. **Supply** forecasting additionally needs recipes, inventory, waste, lead times, stockouts — out of scope until that data exists.
- **NL** — query-plan generation only (§8).
- **Router** — trivial rules (analytics vs. forecast vs. standing view). No AI picking AI.

## 11. UI / UX

- **Mobile-first**, fully responsive; owners are often away from a laptop.
- **Collapsible left nav** (Claude-style toggle); collapsed → tiles reflow responsively and stay interactive.
- **Nested, data-driven sidebar** (department → feature); clicking a leaf loads that dashboard into the main area.
- **MVP dashboard:** 6–10 trusted, reconciled KPIs; CSV export; `i` tooltips (definition, freshness, refund/tax treatment).
- **Later (NL phase):** generative tiles on a shared board, tile-zoom modal (blurred backdrop), **Ask-this-tile** context chip, richer exports (PDF/XLSX).
- **NL box:** text summary + citation in-box, chart lands on the board; **draft persistence** (non-sensitive box only).
- **Presets + slash commands:** save named views (e.g. `/morning`), editable/deletable.
- **Typography:** body = **Inter** (letter-spacing −2%); H1/H2 = **Inter Tight** (letter-spacing −4%).

## 12. Phasing roadmap

| Phase | Build | Gate |
|---|---|---|
| **0 — Foundations & definitions** | Obtain Warely API docs + representative payloads; define 15–25 canonical metrics, retention policy, threat model, reconciliation rules, timezone/business-day; portal shell + auth (Access + Google/MFA + JWT validation + RBAC) + security baseline. | Warely docs + sample payloads (normal, modifiers, discounts, refunds, voids, partial payments, pagination). |
| **1 — Ingestion & trust** | Idempotent ingestion, immutable source events, canonical tables (integer sen, KL timezone), monitoring, D1→R2 backups, per-period reconciliation against Warely. | Phase 0 done. |
| **2 — Trusted sales dashboard** | Mobile dashboard with 6–10 reconciled KPIs, CSV export, tooltips, saved presets/slash views. | Reconciliation green. |
| **3 — Item costs + menu engineering** | Manual item-cost entry / spreadsheet import → menu engineering. | Phase 2 stable. |
| **4 — Constrained NL query-plans** | JSON query-plans over approved sales metrics; generative tiles/board + Ask-this-tile; batch infra only if needed. | Catalogue mature + trusted. |
| **5 — Forecasting** | Demand forecasting after sufficient history + successful backtests vs baselines. | Enough history. |
| **Later (separate projects)** | Document/OCR ingestion; accounting **exports/integration**; **payroll via integration** — each its own spec. Multi-outlet compare UI; WhatsApp interface. | Decisions deferred. |

**Payroll and accounting are set aside** — not in the active roadmap; revisited later, most likely as integrations, with their own specs.

## 13. Dependencies, risks & open questions

- **Warely API (blocks Phase 0):** confirm read endpoints expose line items, timestamps, modifiers, discounts, voids/refunds, partial payments, payment types, table ids, pagination; confirm external pulls allowed; get "read free / create billed" in writing. Exact Phase-2 KPIs and catalogue are **provisional** until docs + sample payloads arrive.
- **Cost data:** margins/menu-engineering need item costs (manual entry/import in Phase 3); revenue/net sales come first.
- **The real cost is time,** not Cloudflare: debugging data discrepancies, reconciliation, accountant review, statutory updates (when/if payroll returns), incident response, maintenance.
- **Payroll/accounting parked:** deliberately deferred; when revisited, default to integrating established Malaysian software rather than building engines.
- **PDPA & retention:** designed for before employee/financial data is introduced.

## 14. Cost estimate

- **MVP (Phases 0–2): ~$0–5/month** — Cloudflare free tiers (Workers/Pages/D1/R2/Access/Cron), possibly Workers Paid ($5/mo) for headroom/reliability.
- **Later phases:** Workers AI beyond 10k neurons/day → paid; larger data → possible D1/R2 overage. Still low, but **not** covered by the MVP figure.
- No GPU, no VPS, no per-seat SaaS. Dominant cost is owner/maintenance time.

## 15. Success criteria

- On a phone, the owner sees trusted, reconciled KPIs within seconds.
- **"Yesterday's net sales" reconciles exactly with Warely** — the gating test before any advanced feature.
- Source records are append-only and retained; only UI artifacts are binnable (14-day restore).
- (Later) a plain-English request returns a correct, richly-cited chart from the approved catalogue.
- The system's stored behaviour is auditable and does not degrade over time.

## 16. Revision history

- **v2 (2026-07-21):** Reframed around trustworthy/reconciled numbers first, after external review. NL layer changed from text-to-SQL to validated query-plans over a metric catalogue. Added reconciliation, immutable source events, integer-sen money, KL timezone/business-day, append-only records + 7-year retention + D1→R2 backups. Hardened auth (JWT validation, RBAC, CSRF/CORS/CSP, rate limiting, PDPA, no sensitive localStorage). Removed batch/OCR/generative-board from MVP. Fixed phasing (menu engineering after cost entry; forecasting after backtesting; supply forecasting needs more than POS). **Payroll and accounting set aside.**
- **v1 (2026-07-21):** Initial brainstormed design.
