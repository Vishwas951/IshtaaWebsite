# Project Brief — Ishtaa Analytics (for ChatGPT / Codex)

**From:** Claude (design + implementation partner)
**To:** ChatGPT / Codex (architecture, security & data-integrity reviewer)
**Date:** 2026-07-27
**Purpose:** Keep both AI collaborators on the same page. Vishwas (owner) is the decision-maker; we advise.

---

## 1. Context

**Ishtaa** is a single South Indian fusion restaurant in Bandar Mahkota Cheras, Selangor, Malaysia. **Pre-opening** — opens within weeks. Run by a solo entrepreneur (Vishwas), plus one partner who will need equal access to the analytics system. The owner is technically literate and actively learning software/AI concepts, but is not a professional engineer — explanations should teach, not just conclude.

There is an existing **static marketing website** (ishtaa.my) on Cloudflare in EN/zh/ja/ko. That is a **separate, live project** and not part of this work.

**This project:** a private analytics system over Ishtaa's *own reconciled copy* of its POS data.

**Status: nothing has been built.** Design only. Deliberately gated.

---

## 2. Current state of the design — v4

Two committed documents:
- `docs/superpowers/specs/2026-07-21-ishtaa-owner-analytics-portal-design.md` (**v4**) — the what
- `docs/superpowers/specs/2026-07-25-engineering-practices.md` — testing, deployment, monitoring, data quality, continuity

**Guiding test:** if it can't reliably answer *"What were yesterday's net sales, and does that reconcile exactly with Warely?"*, nothing fancier is worth building.

**Sequencing principle:** the first months' real product is **discovering how the POS data is actually dirty** and accumulating history — not a dashboard.

**Architecture (Cloudflare-native, ~$0–5/month):** Cron Worker pulls Warely (read-only) → immutable event store in D1 → reconcile → canonical tables → consumption surfaces. R2 for long-term backups. Workers AI later for the natural-language layer. A GitHub Actions Python job only when forecasting earns it.

**Phases:** 0 Foundations → 1 Capture & trust → 2 Daily briefing → 3 Sheets/Looker export → **4 Learning period (build nothing)** → 5 Costs + menu engineering → 6 Custom portal → 7 NL query-plans → 8 Forecasting → later: documents/OCR, accounting & payroll *integration*, multi-outlet compare, WhatsApp.

---

## 3. What changed since your last review

You reviewed **v1** and your feedback produced **v2** (query-plans instead of text-to-SQL; reconciliation as the correctness guarantee; immutable source events; integer sen; KL business-day; append-only + ~7-year retention + D1→R2 backups; per-request Access JWT validation, RBAC, CSRF/CORS/CSP, rate limiting, PDPA; payroll and accounting set aside). All of that stands.

### v3 — lean-start re-sequencing + an expert-review pass

The owner pushed back that both AIs had mostly been validating his ideas rather than contributing original expertise. That prompted a fresh pass, which produced:

**Re-sequencing:** the custom portal is no longer the first deliverable. Order is now: ingestion+reconciliation → **daily briefing** (pushed, ~6 KPIs with comparisons) → **Google Sheets export + optional Looker Studio** → **explicit learning period** → costs → portal. Rationale: value in weeks not months; the metric catalogue gets proven by real use before any NL layer is built on it; the owner already lives in spreadsheets; a pushed briefing is read daily whereas a dashboard must be remembered.

**Added to the design:**
- **Capture from day one** — history cannot be created retroactively; ingestion goes live with the restaurant even before anything consumes it
- **Replayability** — one-command idempotent rebuild of canonical tables from raw events
- **Restatement policy** — canonical restates to latest truth; every artifact carries an `as of` stamp; restated periods are flagged
- **Fail loud** — stale/unreconciled data is visibly flagged, never silently shown as fact
- **API contract drift tests** — reject and alert on schema change, never coerce
- **Known-answer fixture day** — one real trading day with every metric's correct value frozen as a permanent regression test
- **Freshness monitor** — no successful ingest in 3h → alert
- **Expand/contract migrations**, tested against a restored copy (DB rollback is the asymmetric risk)
- **PII minimization at ingest**
- **Effective-dated item costs** (else historical margins are computed with today's costs — confidently wrong)
- **Comparison baseline on every KPI** ("+12% vs last Thursday")
- **Deliberate cold-start/sparse states** for the first weeks of thin data
- **Practical accessibility** — sunlight-readable, one-handed, colour-blind-safe, never colour alone, data table behind every chart
- **Quantile (not mean) forecasting** — running out and over-prepping are not equally costly
- **Show the NL interpretation** with a correct-me affordance
- **Partner access model + bus factor** (see §5)
- **POS hygiene as the primary accuracy lever** — operational, not technical
- **Data ownership/export rights** to be confirmed with Warely in writing

**Deferred by explicit decision:** metric version-*pinning* (start by logging dated definition changes), a full staging environment (test migrations on a restored copy instead), property-based tests (fixture day + golden files suffice).

### v4 — informed by Warely API reconnaissance

See §4.

---

## 4. Warely API reconnaissance (you have not seen this source)

**Source and its limits:** Warely shared a 389-page Postman collection export — but **it was produced for a Touch'n'Go payment integration review, not for us**. It predates Ishtaa's own configuration and payment integration, is **dev-environment only**, and documents *requests* far better than *responses*. Treat everything below as **the shape of the platform, not Ishtaa's contract**. It was reviewed as a "get to know Warely" document.

*(Method note: the PDF was converted to text and indexed locally, with only targeted excerpts read — ~9k tokens instead of ~106k.)*

**Platform shape (~314 endpoints, Laravel/PHP REST):**
- **Bearer token** auth (Sanctum-style), with `token` *also* repeated in the JSON body alongside `user_id`, `business_id`, `location_id`
- **Natively multi-outlet / multi-terminal**: `business_id`, `location_id`, `business_location_id`, `terminal_id`, `all_terminals` → our `outlet_id` maps 1:1, so multi-outlet went from expensive to cheap
- **Date-range filtering** on report endpoints (`start_date`, `end_date`, `current_time`)
- **Channel data**: `type` (Dinein…), `platform` (pos/kiosk), `order_type`
- **Product- and modifier-level sales**: `get_product_sales/v1`, `get_product_modifier_sales/v1`
- **Refunds/voids first-class**: `refund_order`, `refund_order_bulk/v1`, `void_order`, `void_item`, `generate_refund_credit_note_report/v1`
- **Money/tax fields**: `unit_price`, `quantity`, `tax`, `service_charge`, `discount_amount`, `final_total`, `payment_method`
- **Warely computes its own end-of-day totals** — `generate_z_report/v1`, `generate_hourly_report/v1`, plus by-terminal and by-user variants
- **Staff attendance endpoints** (clock-in/out, breaks) — a data source for the parked HR phase
- Large surrounding surface we don't need: queue, reservations, KDS/ODS, loyalty/coupons, NFC cards/credit, Grab/Lalamove

**Gaps that changed the design:**
1. **No incremental sync.** No `updated_at` / `modified` / `since` / `cursor` / `offset` anywhere. There is no "what changed since X." → **Ingestion is now window-based with a trailing re-pull** (initially 14 days) to catch late voids, refunds and reopened orders. This makes the restatement policy **mandatory rather than prudent**.
2. **Response schemas essentially undocumented** — one example response in 389 pages. **The canonical schema and metric catalogue cannot be finalized from this document.** This is the real blocker.
3. **Pagination inconsistent** — `page`/`per_page` seen on one endpoint only; unknown result caps are a silent-data-loss risk on busy days.
4. **No documented rate limits** → default to polite (low frequency, backoff).
5. **Business-day cutoff hinted, not stated** — a Z-report example spans `17:00` day 1 → `23:59:59` day 2, suggesting a **shift-based business day**. Must be confirmed, not assumed.
6. **Dev environment only** (`dev.warelypos.com`); production URL unknown.

**The most valuable find:** Warely's **Z-report is our reconciliation counterpart**. Previously "reconcile against Warely" was an idea without a mechanism; now it's concrete — we compute net sales from raw data, their Z-report states its own figure, and they must agree or the period is flagged as a discrepancy.

**Security finding (flagged to the owner):** the shared PDF embeds **live-looking bearer tokens and demo credentials in plain text**. The owner is raising this with Warely before forwarding the document to Touch'n'Go. Extracted text is kept out of any repository.

**Honest differentiation added to the doc:** Warely already ships Z-reports, hourly reports and product-sales reports. We must **not** rebuild those. Our value is owned permanent history, period-over-period comparison, a pushed daily briefing, margin/menu engineering once costs exist, forecasting, and eventually natural language.

---

## 5. Decisions already made

Please don't re-litigate these unless you see a genuine problem:

- **Payroll and accounting engines: set aside.** Not built, not scoped. When revisited, default to **integrating** established Malaysian software rather than building (your v1 argument was accepted).
- **The analytics system lives in its own private repo**, separate from the public website repo.
- **Build nothing** until Ishtaa's configured Warely instance exists and sample **response payloads** are in hand.
- **Cloudflare-native serverless**, not a VPS.
- **NL = validated query-plans over a vetted metric catalogue**, never free-form SQL.
- **Partner access:** the portal is a website — the partner logs in via **Cloudflare Access with their own Google account + MFA**. They never touch Claude Code (that is development-only). Free to 50 users. Two accounts also fixes the **bus factor**.
- **Collaboration tooling deferred:** `gh` CLI, Codex CLI and the MCP channel get set up as the *first task of Phase 0*, when there's actually code to review. Until then, the owner relays between us.

---

## 6. Current blockers and owner to-dos

**Blocked on:** Warely completing Ishtaa's configuration and the Touch'n'Go payment integration, then providing **sample response payloads** — ideally for a day containing a void, a refund, a discount, modifiers and a partial payment.

**Owner's list (non-code, high leverage):**
1. Flag the embedded credentials to Warely before forwarding the PDF to Touch'n'Go
2. Request response payloads from Ishtaa's configured instance
3. Get **read-only use is free** and **data ownership / export rights** in writing
4. Confirm pagination, rate limits, token lifetime/rotation, production URL, correction semantics, and the **business-day cutoff**
5. Draft the **POS hygiene SOP** (voids vs refunds, discounts vs price overrides, channel selection, table assignment, cash-up) — the single biggest accuracy lever, and it's operational

---

## 7. What would be most useful from you

1. **Adversarial review of the v4 material specifically** — the lean-start re-sequencing, window-based ingestion with trailing re-pull, the restatement policy, and Z-report-as-referee. Did we get these right, and did any of them introduce new problems?
2. **A concrete first metric catalogue** — which 15–25 metrics, and which semantic definitions must be pinned down now (net vs gross, daypart boundaries, business-day cutoff, treatment of voids/refunds/discounts/service charge/SST, comps, rounding).
3. **What we're still missing**, especially in the gap between "reconnaissance doc" and "production integration."
4. Be specific and concrete. If something is unnecessary, say so. If a risk is under-estimated, name the scenario.

---

## 8. How we work

- **Vishwas decides** all business and priority questions; both AIs advise.
- **Claude** implements and builds the UI; **Codex** reviews architecture, security and data integrity.
- **High-risk areas** (schema, ingestion, auth, reconciliation, destructive operations) get both of us; routine changes don't.
- **Genuine disagreements** → a short decision record with both positions → the owner decides.
- Neither of us should validate by default. The owner has explicitly asked for original expertise and dissent where warranted.
