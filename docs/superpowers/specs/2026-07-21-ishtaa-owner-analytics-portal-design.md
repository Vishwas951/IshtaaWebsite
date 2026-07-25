# Ishtaa Owner Analytics — Design Doc

**Status:** Draft for review — **v3** (lean-start sequencing + expert review pass)
**Date:** 2026-07-25
**Author:** Vishwas + Claude
**Companion doc:** `docs/superpowers/specs/2026-07-25-engineering-practices.md` (testing, deployment, monitoring, data quality, continuity)

> **Guiding test:** if the system cannot reliably answer *"What were yesterday's net sales, and does that reconcile exactly with Warely?"*, nothing fancier is worth building — it would only make unreliable data look impressive.

> **Sequencing principle (v3):** the first months' real product is not a dashboard — it is **discovering how the POS data is actually dirty**, and accumulating history. Ship the smallest thing that creates that feedback loop, keep learning while the restaurant runs, and build the crafted portal once its requirements are proven rather than guessed.

---

## 1. Summary

Ishtaa keeps its **own reconciled copy** of its operational data, and consumes it through progressively richer surfaces: a **daily briefing** first, a **spreadsheet/BI export** for exploration, and eventually a **custom mobile portal** with a natural-language layer.

It **assists**. It is not a licensed accountant or tax advisor and files nothing.

## 2. Goals

- Own and reconcile raw POS data so analysis isn't capped by the POS's stock reports.
- Deliver value in weeks (daily briefing), not months.
- Build a metric catalogue proven by real use before automating questions over it.
- Later: menu engineering (once costs exist), forecasting (once history exists and backtests pass), custom portal + NL.
- Cheap: ~$0–5/month. Open-weight models on free tiers, no GPU, no VPS.
- Security and data handling appropriate to sensitive business data.

## 3. Non-goals (now)

- **No free-form text-to-SQL.** NL emits validated query-plans over a catalogue (§9).
- **No payroll or accounting engine.** Set aside; revisited later, most likely as integration.
- **No custom portal in the first release** — earned later (§12).
- No OCR/document ingestion, no drag-and-drop chart builder ever, no real-time streaming.
- No multi-tenant SaaS. No multi-outlet UI yet (schema is outlet-aware so it's cheap to add).
- No capability surfaced whose data we don't yet have.

## 4. Core principles

**4.1 Reliable, reconciled numbers before anything clever.** Trust is the product.

**4.2 Capture from day one.** History cannot be created retroactively. Ingestion goes live with the restaurant, even before anything consumes it.

**4.3 Fail loud, never silent.** A stale or unreconciled dashboard looks perfectly healthy — that is the dangerous failure. Unverified data is visibly flagged, never quietly shown as fact.

**4.4 Explicit stored state, never model memory.** What the system knows about how you work lives in versioned, auditable config it re-reads every time. Edits are confirm-before-commit with effective dates and an audit trail.

**4.5 The LLM interprets; deterministic code and the database compute.** The model never authors SQL and never computes numbers.

**4.6 Reconciliation is the correctness guarantee.** "The database does the maths" prevents arithmetic errors, not semantic ones. Every period is reconciled against Warely before being trusted.

**4.7 Records are append-only; retention is real.** Corrections are reversals/superseding entries. ~7-year retention (Malaysian tax). The 14-day restorable bin applies to **UI artifacts only**, never records.

**4.8 Confirm-before-commit.** Destructive actions need a typed phrase; consequential writes show exactly what changes. Reads are never gated.

**4.9 Minimize what we hold.** Don't ingest customer PII we don't need — data never held cannot leak or create PDPA duties.

**4.10 Assist, don't advise.** Every exported figure is a reviewable draft.

## 5. Architecture

```
 Warely POS API ──▶ Cron Worker (ingest, read-only)
                         │
                         ▼
                  immutable event store (D1) ──▶ replay/rebuild ──┐
                         │                                        │
                    reconcile vs Warely                           │
                         ▼                                        ▼
                  canonical + summary tables (D1) ────▶ R2 (backups)
                         │
        ┌────────────────┼────────────────┬──────────────────────┐
        ▼                ▼                ▼                      ▼
  Daily briefing   Sheets export    Custom portal          Workers AI
  (email/Telegram)  → Looker Studio  (later phase)       (query-plans, later)
     PHASE 2          PHASE 3          PHASE 6               PHASE 7
```

- **Ingest** — Cloudflare Cron → Worker → Warely (read-only → no Warely fees) → immutable source events in D1. Idempotent; safe to re-run.
- **Reconcile & canonicalise** — build canonical tables from events; reconcile each period (§8) before marking trusted. **Rebuild is a single idempotent command** — the reason we keep raw events at all.
- **Warehouse (D1)** — free tier ≈ 500 MB/db, 5M row-reads/day, 100k row-writes/day; ample for an indexed single outlet. Long-term retention via scheduled **D1 → R2 export** (Time Travel is 7/30 days — not a backup).
- **Consumption surfaces** — added in phase order, each reusing the same canonical tables.
- **Portal (later)** — Cloudflare Pages behind **Cloudflare Access**; the Worker API **validates the Access JWT on every request**.

## 6. Data model

Every fact carries `outlet_id`. **Money as integer sen, never floating point.** Time is explicit `Asia/Kuala_Lumpur` with a defined **business-day cutoff**; overnight-order handling specified.

- **Source event store (append-only, immutable):** every order/line/payment as received — `source_id`, `version`/content hash, `status` (open/closed/void/refunded/corrected), `outlet_id`, source + ingest timestamps. Orders get reopened, voided, partially refunded, moved across business dates: we keep the history, not a deduped latest row.
- **Canonical tables (derived, rebuildable):** clean indexed sales/line-item/payment tables.
- **Summary tables:** period aggregates; later menu-engineering and forecast outputs.
- **Metric catalogue (config):** approved metrics with definitions; every definition change is logged and dated.
- **Config (effective-dated, versioned):** **item costs**, templates/presets, catalogue entries — with audit links.
- **Audit log (immutable / separately protected):** who changed what, when, old→new.
- **UI-artifact bin:** soft-deleted tiles/presets, 14-day restore. Records never go here.

## 7. Restatement policy (decide before ingestion ships)

Late corrections change past numbers. Without a stated policy the same question asked twice returns two answers and trust collapses. **Policy: canonical tables always reflect latest known truth (restating), and every delivered artifact — briefing, export, chart — carries an explicit `as of <timestamp>` stamp.** A restated period is flagged in the next briefing so a changed number is never silent.

## 8. Reconciliation

Each period is checked against Warely's own totals before being trusted: order count, gross sales, discounts, voids, refunds, taxes, service charge, payment totals, net sales. Status (`reconciled` / `discrepancy` / `unverified`) is attached to the data and **shown on every surface that displays it**. Metric definitions state exactly how refunds, voids, taxes and service charge are treated.

## 9. Natural-language layer — query-plans, not SQL (Phase 7)

The model emits a constrained JSON **query-plan**:

```json
{ "metric": "net_sales", "group_by": "day",
  "filters": { "date_from": "2026-08-01", "date_to": "2026-08-31", "daypart": "lunch" },
  "chart": "line" }
```

The server validates it against the semantic catalogue and compiles the SQL itself — so answers are *trustworthy*, not merely syntactically valid.

- NL is limited to **sales analytics only** — never payroll, employee PII, uploaded documents, or raw financial records.
- **Always show the interpretation** ("Interpreted as: net_sales · daily · 1–31 Aug · dine-in") with a correct-me affordance — the UX guard against confidently-wrong.
- **Citations** show metric definition + version, filters, freshness, refund/tax treatment, source, and reconciliation status.
- Unanswerable questions are logged as **catalogue-expansion requests**, not errors.
- By Phase 7 the catalogue is derived from questions actually asked during the learning period (§12, Phase 4).

## 10. Security & auth

- **Cloudflare Access**, individual **Google accounts + enforced MFA**. Worker **validates the Access JWT** (signature, issuer, audience, expiry) **on every request** — Access in front of a Worker does not remove this.
- **Partner access:** the portal is a website; the partner logs in with their own Google account. They never touch Claude Code (that is development-only). Free to 50 users. **Two accounts also fixes the bus factor** — the business isn't locked out if one account is lost.
- **RBAC** even for a handful of users; short sessions, prompt revocation. Destructive actions attributable and audited.
- **CSRF** on writes; strict **CORS**/**CSP**; **rate limiting**.
- **Narrow machine credentials** for ingestion; no broad API keys.
- Secrets never in git; **portal lives in its own private repo**, not the public website repo.
- **PDPA** obligations apply to any personal data; minimize what is ingested (§4.9).

## 11. Models & algorithms

- **Sales KPIs** — SQL over canonical tables. No ML.
- **Menu engineering** — popularity × margin quadrants; requires **effective-dated** item costs (computing margins with today's cost against last quarter's sales is confidently wrong).
- **Demand forecasting** — only after sufficient history and **backtesting against weekday/daypart baselines**. Use **quantile forecasts, not means**: running out and over-prepping are not equally costly, so prep targets need a coverage level, not an average. Supply forecasting additionally needs recipes, inventory, waste, lead times — out of scope until that data exists.
- **NL** — query-plan generation only.
- **Router** — trivial rules. No AI picking AI.

## 12. Phasing roadmap

| Phase | Build | Gate |
|---|---|---|
| **0 — Foundations & definitions** | Warely docs + payloads; metric definitions; **restatement policy**; retention + threat model; timezone/business-day; private repo + secrets hygiene | Warely docs & sample payloads |
| **1 — Capture & trust** | Idempotent ingestion, immutable events, canonical tables (integer sen, KL time), reconciliation, **contract tests**, **fixture-day test**, **freshness monitor**, D1→R2 backups, **replay command** | Phase 0 |
| **2 — Daily briefing** | Scheduled digest: ~6 KPIs **each with a comparison baseline**, top/slow movers, reconciliation status, `as of` stamp. Email or Telegram (WhatsApp needs Meta verification + per-conversation pricing) | Reconciliation green |
| **3 — Export & explore** | Nightly summary export **D1 → Google Sheets**; optional **Looker Studio** dashboards; partner access via Google. Export stays useful permanently (accountant, ad-hoc analysis) | Phase 2 |
| **4 — Learning period** *(no new build)* | Read the briefing daily against reality; triage discrepancies; **write the POS hygiene SOP**; log real questions → grow catalogue; accumulate history | ongoing, ~2–3 months |
| **5 — Item costs + menu engineering** | Effective-dated cost entry/import → popularity × margin quadrants | Phase 4 learnings |
| **6 — Custom portal** | Branded mobile-first portal: KPI dashboard, presets + slash commands, `i` tooltips, **cold-start states**, **practical accessibility** (§13) | Requirements proven by Phase 4 |
| **7 — NL query-plans** | Catalogue-backed NL, generated tiles, tile-zoom, Ask-this-tile, interpretation display, cost monitor | Catalogue mature |
| **8 — Forecasting** | Quantile demand forecasts after successful backtests vs baselines | Enough history |
| **Later (separate specs)** | Document/OCR ingestion; accounting & **payroll via integration**; multi-outlet compare (needs normalization — per-seat/per-labour-hour, not raw totals); WhatsApp interface | Deferred |

## 13. UI / UX / Accessibility (Phase 6+)

- **Mobile-first**; owners are often away from a laptop.
- **Every KPI carries a comparison baseline.** "RM 4,230" is noise; "RM 4,230, +12% vs last Thursday" is a decision. Applies to the briefing from Phase 2.
- **Cold-start states designed deliberately** — weeks 1–3 have almost no data and must look intentional, not broken.
- **Never show precision we don't have** — forecasts get ranges.
- Collapsible left nav; nested, data-driven sections; tiles reflow responsively and stay interactive.
- **Practical accessibility** (scoped to a small known audience, not a WCAG programme): readable in **direct sunlight on a phone**, usable one-handed, colour-blind-safe palettes, **never colour alone** to encode meaning, keyboard navigation, visible focus, reduced-motion, and **a data table behind every chart** (which doubles as the export).
- Typography: body **Inter** (−2% letter-spacing); H1/H2 **Inter Tight** (−4%).

## 14. Dependencies, risks & open questions

- **Warely API (blocks Phase 0):** confirm read endpoints expose line items, timestamps, modifiers, discounts, voids/refunds, partial payments, payment types, table ids, pagination; confirm external pulls permitted; get **"read free / create billed" in writing**; confirm **data ownership and export rights** — the independent warehouse protects the data, the contract should protect the right to it.
- **POS hygiene is the largest accuracy lever, and it is operational, not technical.** If staff don't ring voids, discounts and channels correctly, no reconciliation logic saves the numbers. Phase 4 exists largely to find and fix this.
- **Cost data** arrives in Phase 5; margins and menu engineering wait for it.
- **The dominant cost is owner time** — discrepancy triage, SOP writing, maintenance — not infrastructure.
- **Deferred by decision:** payroll/accounting engines (integration preferred), metric version-*pinning* (start by logging dated definition changes; upgrade at Phase 7), full staging environment (test migrations against a copy instead), property-based tests (fixture day + golden files cover most value).

## 15. Cost estimate

- **Phases 0–4: ~$0–5/month** — Cloudflare free tiers (Workers/Pages/D1/R2/Access/Cron), optionally Workers Paid ($5) for headroom. Google Sheets + Looker Studio **$0**. Partner access **$0**. Email digest on a transactional free tier (verify current terms at build time); Telegram **$0**; WhatsApp priced per conversation and needs Meta business verification.
- **Later phases:** Workers AI beyond the daily free allowance → paid; larger data → possible D1/R2 overage. Still low, but not covered by the MVP figure.
- No GPU, no VPS, no per-seat SaaS.

## 16. Success criteria

- Ingestion is live **from opening day**, capturing history before anything consumes it.
- **"Yesterday's net sales" reconciles exactly with Warely** — the gate before any advanced feature.
- A daily briefing arrives every morning, with comparisons, reconciliation status and an `as of` stamp — and is *read*.
- Discrepancies surface loudly; unverified data is never displayed as fact.
- Canonical tables can be rebuilt from raw events with one command.
- By Phase 6, the portal is built against requirements **proven by real use**, not guessed.

## 17. Revision history

- **v3 (2026-07-25):** Re-sequenced to a lean start — daily briefing and Sheets/Looker export precede the custom portal, with an explicit learning period; capture-from-day-one principle. Added: restatement policy, replayability, fail-loud, contract tests, fixture-day test, freshness monitoring, PII minimization, effective-dated costs, comparison baselines, cold-start states, practical accessibility, quantile forecasting, NL interpretation display, partner-access model + bus factor, data-ownership risk, POS-hygiene-as-primary-lever. Deferred by decision: metric version-pinning, staging environment, property tests. Operational material split into the engineering-practices companion doc.
- **v2 (2026-07-21):** Reframed around trustworthy/reconciled numbers after external review; query-plans replaced text-to-SQL; reconciliation, immutable events, integer sen, retention/backups, hardened auth; payroll and accounting set aside.
- **v1 (2026-07-21):** Initial brainstormed design.
