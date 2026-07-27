# Ishtaa Owner Analytics — Design Doc

**Status:** Draft for review — **v7** (architecture review loop closed)
**Date:** 2026-07-27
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
- **Never execute or control payments.** No initiation, capture, refund, or handling of payment credentials — permanently, for any provider. Warely owns the live Touch'n'Go integration; we read the resulting payment attributes *from Warely*. This prohibits payment **execution**, not payment **data**: a separately scoped, read-only settlement feed or export remains possible later for Level-3 reconciliation (§4.11).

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

**4.11 Three levels of truth — never conflate them.**
1. **Source fidelity** — our copy matches Warely. *This is all reconciliation proves.*
2. **Operational truth** — Warely reflects what actually happened in the restaurant. Broken by mis-keying at the till; addressed by the POS hygiene SOP. **The daily briefing is the instrument** — the owner comparing numbers against lived reality.
3. **Settlement truth** — the money actually arrived (TnG / card / delivery / cash). Needs payment-provider and bank data; **out of scope until a later phase**.

The MVP targets **Level 1 only**, and wording must not overclaim: the badge reads **"Matches Warely,"** never "Verified" or "Correct." Levels 2 and 3 together are also what would surface leakage or fraud — a reason to keep them on the roadmap, and a reason never to imply we have them yet.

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

- **Ingest** — Cloudflare Cron → Worker → Warely (read-only → no Warely fees) → immutable source events in D1. Idempotent; safe to re-run. **Window-based, with a configurable tiered re-pull:** no "changed since" marker is documented (§5.1), so ingestion re-asks on a schedule. The shape is **configuration, not policy** — a provisional hypothesis to be replaced once Warely's correction/refund semantics are known: frequent pulls of the recent window, a nightly medium sweep (starting hypothesis: 14 days), a periodic longer sweep, and an operator-triggered historical resync. All windows are settings, tuned from measured correction lateness.
- **Reconcile & canonicalise** — build canonical tables from events; reconcile each period (§8) before marking trusted. **Rebuild is a single idempotent command** — the reason we keep raw events at all.
- **Warehouse (D1)** — free plan ≈ 5 GB total storage (an earlier 500 MB/db figure in v3 was stale), plus daily row-read/write allowances; ample for an indexed single outlet either way. **Re-verify all platform limits at implementation time.** Long-term retention via scheduled **D1 → R2 export** (Time Travel is 7/30 days — not a backup). **D1 → R2 within one Cloudflare account is operational recovery, not independent disaster recovery** — it does not survive account loss or compromise. A periodic **encrypted off-account copy** is added from Phase 5.
- **Consumption surfaces** — added in phase order, each reusing the same canonical tables.
- **Portal (later)** — Cloudflare Pages behind **Cloudflare Access**; the Worker API **validates the Access JWT on every request**.

## 5.1 What we know about Warely (provisional — reconnaissance only)

Derived from the Postman collection shared for the Touch'n'Go integration review (389 pages, **hundreds of documented requests** — a precise figure is not warranted, since counts vary with method: ~498 request lines, ~340 method+name pairs, ~314 unique names). **This is a "get to know Warely" source, not Ishtaa's final contract:** it predates Ishtaa's configuration and payment-method integration, is dev-environment only, and documents *requests* far better than *responses*. Everything here is provisional until confirmed against Ishtaa's own configured instance.

**Platform shape (unlikely to change for Ishtaa):**
- Laravel/PHP REST API; **Bearer token** auth (Sanctum-style), with `token` also repeated in the JSON body alongside `user_id`, `business_id`, `location_id`.
- **Native multi-outlet and multi-terminal**: `business_id`, `location_id`, `business_location_id`, `terminal_id`, `all_terminals`. Our outlet-aware schema aligns with theirs, which **reduces future migration cost**. It does not make multi-outlet cheap outright: that still needs authorisation boundaries, menu mapping, pricing/timezone/business-rule normalisation, and comparison design.
- **Date-range filtering** on report endpoints (`start_date`, `end_date`, `current_time`).
- **Channel data exists**: `type` (e.g. Dinein), `platform` (pos/kiosk), `order_type` — channel analytics is possible early.
- **Line-item and modifier sales endpoints** exist (`get_product_sales/v1`, `get_product_modifier_sales/v1`) — modifier-level analytics is unusually good coverage.
- **Refunds/voids are first-class**: `refund_order`, `refund_order_bulk/v1`, `void_order`, `void_item`, `generate_refund_credit_note_report/v1`.
- **Money/tax fields present**: `unit_price`, `quantity`, `tax`, `service_charge`, `discount_amount`, `final_total`, `payment_method`.
- **Warely computes its own end-of-day totals** (`generate_z_report/v1`, `generate_hourly_report/v1`, plus by-terminal and by-user variants) — **this is our reconciliation counterpart** (§8).
- **Staff attendance endpoints exist** (`clock-in`, `clock-out`, breaks) — a data source for the parked HR phase when it returns.
- Broad surrounding surface we do not need: queue, reservations, KDS/ODS, loyalty/coupons, NFC cards/credit, delivery integrations.

**Documentation gaps requiring confirmation:**
- **Incremental sync is not documented** in this collection — no `updated_at`, `modified`, `since`, `cursor` or `offset` appears anywhere. **This is absence of evidence, not evidence of absence:** the final Ishtaa API may support it. We therefore *design for the worst case* — window-based pulls with a trailing re-pull — and treat "does a changed-since marker exist?" as a Phase 0 question. If one exists, the re-pull strategy simplifies; the restatement policy (§7) stays regardless.
- **Response schemas barely documented** (one example response in 389 pages) → the canonical schema and metric catalogue **cannot be finalized** from this document.
- **Pagination inconsistent/undocumented** (`page`/`per_page` seen on one endpoint only) → unknown result caps are a backfill risk.
- **No documented rate limits** → default to polite (low frequency, backoff) until told otherwise.
- **Business-day cutoff hinted, not stated:** a z-report example spans `17:00` on day 1 to `23:59:59` on day 2, suggesting a shift-based business day. Must be confirmed, not guessed.
- **Dev environment only** (`dev.warelypos.com`); production URL unknown.

**Handling note:** the shared PDF contains live-looking bearer tokens and demo credentials. It must never enter any repository, and the issue was raised with the owner to relay to Warely.

**Our differentiation, stated honestly:** Warely already provides z-reports, hourly reports and product-sales reports. Those are point-in-time views inside their UI. Our value is what they do *not* do: our own permanent history, trend and period-over-period comparison, a pushed daily briefing, margin/menu engineering once costs exist, forecasting, and later a natural-language layer. We must not rebuild reports Warely already gives you.

## 5.2 Capability matrix, Warely adapter, and client safety

**Capability matrix.** Every Warely capability is tracked in one of three evidence states, each linked to its evidence:
- `confirmed` — demonstrated in an **Ishtaa-specific response payload**
- `indicated` — suggested by the general collection (§5.1)
- `unknown` — requires confirmation or testing

The reconnaissance moved many items from `unknown` to `indicated` and **almost nothing to `confirmed`**. No design decision may rest on an `indicated` item. **Request-derived fields stay `indicated` permanently** until they appear in an Ishtaa-specific *response* payload — a field accepted when creating an order is not proof that a sales-history response returns it.

**Adapter.** A narrow translation layer isolates Warely's shape from ours:

```
Warely API → transport safety checks → restricted immutable raw landing store
           → versioned adapter (validate + translate) → canonical tables
```

**Transport safety checks run before persistence** and are explicitly *not* semantic transformation: exact endpoint/host allowlist, HTTPS enforcement, response-size limit, HTTP status and content-type validation, and correlation metadata. **Authorization headers, cookies and credentials are never stored with the raw response.**

**The ordering is deliberate and corrects the reviewer's proposal.** Placing the adapter *before* the raw store would mean an adapter bug silently destroys data we can never recover, and replay (§4.2/§5) could not repair it. Raw is captured **verbatim, always**; the adapter is a pure, versioned, deterministic function applied *after* that write, so a corrected adapter can be re-run across all history.

Adapter rules:
- **Translation and validation only** — no business logic, no aggregation, no derived metrics.
- **Deterministic and versioned**: replaying version *N* over the same raw store must reproduce byte-identical canonical rows.
- Preserves source identifiers (`business_id`, `location_id`, `terminal_id`, `transaction_id`).
- Schema violations **quarantine and alert — never discard.** The raw payload is already stored; the offending record is flagged and held out of canonical until the adapter is fixed.
- A Warely rename or version bump should require changes **in the adapter and nowhere else**.

**Client safety — "read-only" cannot mean "GET-only."** The collection exposes destructive operations over GET, including `/void_order`, `/auth/delete_account`, `/void_reservation` and `/delete_pos_device` (**13 such endpoints found**). Therefore:
- The client exposes only **named operations**, each bound to a fixed route + method + request schema. **No caller can supply an arbitrary URL or HTTP method.**
- **Endpoint allowlisting is the protection — not verb removal.** Warely uses POST for many legitimate *read* endpoints (33 read-looking endpoints are POST-only, including `get_close_sale_details`), so a blanket "no POST" rule would break ingestion while providing no safety: `/void_order` is a **GET**.
- The Warely-side credential must be scoped by **endpoint permission, not HTTP verb**, and that scoping must be **demonstrated, not promised** (§14).

## 6. Data model

Every fact carries `outlet_id`. **Money as integer sen, never floating point.** Time is explicit `Asia/Kuala_Lumpur` with a defined **business-day cutoff**; overnight-order handling specified.

- **Source event store (append-only, immutable):** every order/line/payment as received — `source_id`, `version`/content hash, `status` (open/closed/void/refunded/corrected), `outlet_id`, source + ingest timestamps. Orders get reopened, voided, partially refunded, moved across business dates: we keep the history, not a deduped latest row.

  **Unresolved tension — raw retention vs PII minimisation (§4.9), to be settled at Phase 0.** "Verbatim forever" conflicts with minimisation *if* Warely responses carry customer names, phone numbers, addresses or tokens. Phase 0 must establish: (a) whether Warely can omit customer PII from the endpoints we consume; (b) if not, what shorter restricted retention applies to full-fidelity raw; (c) which privacy-minimised fields are retained long-term. **Proposed resolution shape:** a versioned, documented **redaction list** applied at landing, covering only fields the adapter never reads — preserving replay fidelity for everything we actually compute while limiting PII exposure; full-fidelity raw, if ever needed, kept for a short debugging window only. Canonical tables exclude unnecessary PII regardless.
- **Canonical tables (derived, rebuildable):** clean indexed sales/line-item/payment tables.
- **Payments (child table, never order fields):** one order may be split across several tenders, so payments are one-to-many. Provider-neutral shape: method code/name, provider, provider reference, amount in sen, currency, status, paid timestamp, refunded amount. **The Touch'n'Go mapping is unknown** until Warely completes that integration.
- **Summary tables:** period aggregates; later menu-engineering and forecast outputs.
- **Metric catalogue (config):** approved metrics with definitions; every definition change is logged and dated.
- **Config (effective-dated, versioned):** **item costs**, templates/presets, catalogue entries — with audit links.
- **Audit log (immutable / separately protected):** who changed what, when, old→new.
- **UI-artifact bin:** soft-deleted tiles/presets, 14-day restore. Records never go here.

## 7. Restatement policy (decide before ingestion ships)

Late corrections change past numbers, and because Warely offers no "changed since" marker (§5.1) we cannot detect them except by re-asking. Without a stated policy the same question asked twice returns two answers and trust collapses. **Policy: canonical tables always reflect latest known truth (restating), and every delivered artifact — briefing, export, chart — carries an explicit `as of <timestamp>` stamp.** A restated period is flagged in the next briefing so a changed number is never silent.

## 8. Reconciliation

Each period is checked against Warely's own totals before being trusted: order count, gross sales, discounts, voids, refunds, taxes, service charge, payment totals, net sales. **The counterpart is a candidate primary reconciliation input, not yet the authority:** Warely's `generate_z_report/v1` (plus `generate_hourly_report/v1`, refund/credit-note reports and the by-terminal/by-user variants) are **reconciliation inputs**. Confirm at Phase 0: their **scope** (outlet / terminal / user / shift), their **close and finality behaviour**, and **how later refunds are treated**. Full reconciliation will likely require **Z-report + refund report + payment totals together**, not one figure.

**Contradiction this surfaces — must be resolved at Phase 0.** If a Z-report is **frozen at close** while our canonical **restates** on late corrections (§7), the two legitimately diverge over time, and a naive comparison would report a permanent "mismatch" that is not an error. Resolution shape: reconcile **as-of-close figures** against the frozen Z-report — a fixed comparison that must always hold — and track post-close restatements as a **separate, explicitly reported delta**. Which behaviour Warely actually has is an open Phase 0 question, and the answer changes the reconciliation design. Status (`reconciled` / `discrepancy` / `unverified`) is attached to the data and **shown on every surface that displays it**. Metric definitions state exactly how refunds, voids, taxes and service charge are treated.

Two consequences of the trailing re-pull (§5):
- **Reconciliation status is re-evaluated on every re-pull, and can regress.** A day that was green can turn amber when a late refund changes Warely's own Z-report. Status is a *current fact*, never a permanent stamp — and a regression is surfaced in the next briefing.
- **Guard against double counting** across the `all_terminals` / `is_combined_report` / by-terminal / by-user report variants: ingest one canonical shape, never both a combined and a per-terminal view of the same period.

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
| **0 — Foundations & definitions** | Capability matrix; metric definitions; **restatement policy**; retention + threat model; timezone/business-day; private repo + secrets hygiene. **Exit criteria (all required):** sanitised Ishtaa-specific documentation · representative response payloads · a dedicated read-only credential · **demonstrated proof it cannot create/modify/refund/void** · pagination and rate-limit rules · historical/backfill limits · token expiry and rotation · production/sandbox details · data ownership + external-retention permission · written pricing confirmation · API change/deprecation notification process · TnG payment-method mapping | All exit criteria met |
| **1 — Capture & trust** | Idempotent ingestion, immutable events, canonical tables (integer sen, KL time), reconciliation, **contract tests**, **fixture-day test**, **freshness monitor**, D1→R2 backups, **replay command** | Phase 0 |
| **2 — Daily briefing** | Scheduled digest: ~6 KPIs **each with a comparison baseline**, top/slow movers, reconciliation status, `as of` stamp. Email or Telegram (WhatsApp needs Meta verification + per-conversation pricing) | Reconciliation green |
| **3 — Export & explore** | Nightly summary export **D1 → Google Sheets**; optional **Looker Studio** dashboards; partner access via Google. Export stays useful permanently (accountant, ad-hoc analysis). **Security: summaries only, no customer-level data, named individual access, no public-link sharing (re-check after any Looker share), periodic permission review** | Phase 2 |
| **4 — Learning period** *(no new build)* | Read the briefing daily against reality; triage discrepancies; **write the POS hygiene SOP**; log real questions → grow catalogue; accumulate history | ongoing, ~2–3 months |
| **5 — Item costs + menu engineering** | Effective-dated cost entry/import → popularity × margin quadrants | Phase 4 learnings |
| **6 — Custom portal** | Branded mobile-first portal: KPI dashboard, presets + slash commands, `i` tooltips, **cold-start states**, **practical accessibility** (§13) | Requirements proven by Phase 4 |
| **7 — NL query-plans** | Catalogue-backed NL, generated tiles, tile-zoom, Ask-this-tile, interpretation display, cost monitor | Catalogue mature |
| **8 — Forecasting** | Quantile demand forecasts after successful backtests vs baselines | Enough history |
| **Later (separate specs)** | Document/OCR ingestion; accounting & **payroll via integration** (staff-hours source identified: attendance endpoints); multi-outlet compare — **now cheap**, since Warely is natively multi-outlet and our schema already aligns, though comparison still needs normalization (per-seat/per-labour-hour, not raw totals); WhatsApp interface | Deferred |

## 13. UI / UX / Accessibility (Phase 6+)

- **Mobile-first**; owners are often away from a laptop.
- **Every KPI carries a comparison baseline.** "RM 4,230" is noise; "RM 4,230, +12% vs last Thursday" is a decision. Applies to the briefing from Phase 2.
- **Cold-start states designed deliberately** — weeks 1–3 have almost no data and must look intentional, not broken.
- **Never show precision we don't have** — forecasts get ranges.
- Collapsible left nav; nested, data-driven sections; tiles reflow responsively and stay interactive.
- **Practical accessibility** (scoped to a small known audience, not a WCAG programme): readable in **direct sunlight on a phone**, usable one-handed, colour-blind-safe palettes, **never colour alone** to encode meaning, keyboard navigation, visible focus, reduced-motion, and **a data table behind every chart** (which doubles as the export).
- Typography: body **Inter** (−2% letter-spacing); H1/H2 **Inter Tight** (−4%).

## 14. Dependencies, risks & open questions

- **Warely API (blocks Phase 0).** Reconnaissance (§5.1) tells us the system's shape; it does **not** unblock build. Confirm against **Ishtaa's own configured instance**, once Warely finishes configuration and the Touch'n'Go payment integration:
  1. **Actual response payloads** for `get_all_sales/v1`, `get_product_sales/v1`, `view_order`, `generate_z_report/v1`, `generate_refund_credit_note_report/v1` — including modifiers, discounts, a void, a refund, a partial payment and a reopened order. *(Highest priority — the catalogue cannot be finalized without these.)*
  2. Does `get_all_sales/v1` return **line items**, or headers only? (Headers-only implies a `view_order` call per transaction — materially more load and rate-limit risk.)
  3. **Pagination**: which endpoints paginate, parameters, page size, result caps.
  4. **Rate limits** and acceptable polling frequency for a server-side read-only integration.
  5. **Token lifetime/rotation**; availability of a long-lived read-only service credential for an unattended job.
  6. **Production base URL** and differences from dev.
  7. **Correction semantics**: does a later void/refund/reopen reappear in a date-window query under its original date? (Sets the trailing re-pull window.)
  8. **Timezone and business-day cutoff** for Ishtaa specifically (the 17:00 shift boundary seen in examples).
  9. Written confirmation: **read-only use is free**, plus **data ownership and export rights**.
  10. Heads-up that the shared PDF embeds live-looking tokens and demo credentials.
- **Payment mix becomes a first-class metric** once Touch'n'Go is integrated: `payment_method` breakdown (TnG / cash / card) belongs in the catalogue.
- **The 14-day trailing window is an assumption, not a fact.** Measure the observed distribution of correction lateness and tune from data; a correction arriving older than the window is an **alert**, and widens it.
- **Backfill gap risk, and its contingency.** If Warely's API exposes only limited history, our "permanent history" begins the day capture starts — anything earlier is unrecoverable. **Contingency from opening day, requiring no engineering:** the owner preserves Warely's daily exports / Z-reports manually (saved and dated) until API backfill is confirmed. Cheap insurance against the one loss that cannot be undone.
- **The briefing is a data-exposure surface** (owner decision, §16): it carries business financials over email or Telegram, neither of which is confidential. Options: full numbers in the message (convenient) vs. a "briefing ready" nudge linking to an authenticated view (safer).
- **Response timestamp semantics** must be confirmed — server-local, UTC, or offset-carrying. Ambiguity here silently shifts sales between business days.
- **Open with reviewer:** adapter placement relative to the raw store (§5.2). Our position — raw first, always — is written as plan of record pending Codex's response.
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

- **v7 (2026-07-27):** Architecture review loop closed. Codex accepted raw-store-first; final ordering adds **transport safety checks before persistence** (allowlist, HTTPS, size/status/content-type, correlation metadata; credentials never stored with the raw response). **Corrected our own error:** replaced "no mutating code path" with a **named-operation registry** — 33 read-looking Warely endpoints are POST-only, so verb removal would break ingestion while `/void_order` remains a GET; endpoint allowlisting is the real protection. Surfaced and scoped the **raw-retention vs PII-minimisation** tension with a redaction-list resolution shape for Phase 0. Refined the payment non-goal to prohibit payment *execution and control* while preserving a future read-only settlement feed for Level 3. Applied final wording corrections ("Documentation gaps requiring confirmation"; Z-report as candidate primary input).
- **v6 (2026-07-27):** Second Codex round. Corrected overclaiming: "no incremental sync" → "not documented" (design still assumes worst case); precise endpoint count → "hundreds"; "multi-outlet is cheap" → "reduces migration cost"; Z-report → reconciliation *input*, with **the frozen-Z-report vs restating-canonical contradiction** surfaced for Phase 0. Trailing re-pull is now a configurable tiered strategy. Added: request-derived fields stay `indicated`; manual Z-report preservation as capture contingency; Sheets security rules; D1→R2 is operational recovery only, with an off-account encrypted copy from Phase 5. Metric catalogue v0 split into its own document.
- **v5 (2026-07-27):** Codex review incorporated. Added capability matrix (confirmed/indicated/unknown), the Warely adapter (**with raw-store-first ordering, correcting the reviewer's proposal**), client safety rules after finding 13 state-changing GET endpoints, the three-level trust ladder, provider-neutral payments as a child table, expanded Phase 0 exit criteria, reconciliation-status regression and double-count guards, and the permanent non-goal of connecting directly to any payment provider. Corrected the stale D1 storage figure. New risks: measured trailing window, backfill gap, briefing exposure, timestamp semantics.
- **v4 (2026-07-27):** Informed by reconnaissance of the Warely Postman collection (shared for the Touch'n'Go review). Added §5.1 (platform shape, confirmed gaps, handling note, honest differentiation). Ingestion changed to **window-based pulls with a trailing re-pull** because no incremental-sync marker exists; restatement policy upgraded from prudent to mandatory; reconciliation counterpart named (`generate_z_report/v1`); multi-outlet downgraded from expensive to cheap; staff-hours source identified for the parked HR phase; payment-mix added as a metric once TnG is live; Warely question list rewritten to target Ishtaa's configured instance.
- **v3 (2026-07-25):** Re-sequenced to a lean start — daily briefing and Sheets/Looker export precede the custom portal, with an explicit learning period; capture-from-day-one principle. Added: restatement policy, replayability, fail-loud, contract tests, fixture-day test, freshness monitoring, PII minimization, effective-dated costs, comparison baselines, cold-start states, practical accessibility, quantile forecasting, NL interpretation display, partner-access model + bus factor, data-ownership risk, POS-hygiene-as-primary-lever. Deferred by decision: metric version-pinning, staging environment, property tests. Operational material split into the engineering-practices companion doc.
- **v2 (2026-07-21):** Reframed around trustworthy/reconciled numbers after external review; query-plans replaced text-to-SQL; reconciliation, immutable events, integer sen, retention/backups, hardened auth; payroll and accounting set aside.
- **v1 (2026-07-21):** Initial brainstormed design.
