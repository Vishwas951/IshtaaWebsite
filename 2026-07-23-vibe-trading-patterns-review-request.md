# Review Request: Applying "Vibe-Trading" Patterns to the Ishtaa Analytics Portal

**Date:** 2026-07-23
**What we want from you (the reviewer):** a critical second opinion on three proposed design changes, especially Idea 1. Push back where the reasoning is weak. You have no access to our codebase — everything you need is summarized below.

---

## Background A — The existing project (Ishtaa Owner Analytics Portal)

Ishtaa is a single-outlet restaurant in Malaysia. We have a **v2 design doc** (already externally reviewed once) for a private, owner-only analytics portal. Key facts:

- **Data source:** Warely POS, pulled read-only on a cron into our own store. Every ingestion period is **reconciled** against Warely's totals before data is marked trusted.
- **Stack:** Cloudflare-native serverless (Workers + D1 + Pages + R2 + Access). Target cost ~$0–5/month. Money stored as integer sen; Asia/Kuala_Lumpur business-day cutoff; append-only source events; audit log.
- **Core principle:** *the LLM interprets; deterministic code and the database compute.* The model never writes SQL and never computes numbers.
- **Phasing:**
  - Phase 0–1: definitions, ingestion, reconciliation.
  - Phase 2: mobile dashboard of 6–10 trusted, reconciled KPIs (CSV export, tooltips).
  - Phase 3: manual item-cost entry → menu engineering.
  - **Phase 4: natural-language layer.** As currently designed: we build our own NL chat box in the portal. The model (Workers AI, open-weight, free tier ~10k neurons/day) emits a constrained JSON **query-plan** — e.g. `{ "metric": "net_sales", "group_by": "day", "filters": {...}, "chart": "line" }` — which the server validates against a **semantic catalogue of 15–25 approved metrics** and compiles to SQL itself. Answers carry citations (metric definition + version, filters, freshness, refund/tax treatment, reconciliation status). NL is limited to sales analytics only — never payroll, PII, or raw financial records.
  - Phase 5: demand forecasting, gated on backtests beating simple weekday/daypart baselines.
- **Security:** Cloudflare Access (Google + MFA), Worker validates the Access JWT on every request, RBAC, CSRF/CORS/CSP, rate limiting, PDPA-aware.
- **Guiding test:** if the portal can't reliably answer "what were yesterday's net sales, and does it reconcile exactly with Warely?", nothing fancier is worth building.

## Background B — The inspiration (HKUDS/Vibe-Trading, open source, MIT)

A 26k-star AI *trading* research platform: an LLM agent with ~68 tools over market-data sources, backtesting engines, and broker connectors. Its trading machinery is irrelevant to a restaurant, but four of its patterns are notable:

1. It ships an **MCP server** (`vibe-trading-mcp`) so any MCP client (Claude Desktop, Claude mobile app, etc.) becomes its chat front-end — the project builds no bespoke chat UI for that path.
2. **Paper trading before live:** strategies must run against a sandbox before touching money.
3. **Committed mandates:** live trading is gated behind explicit limits (allowed universe, order-size caps, exposure caps) plus a filesystem **kill switch**.
4. Same core split we already use: agent interprets, deterministic engines compute.

Our portal design already independently contains pattern 4, backtest-gating (like 2), append-only auditing, and confirm-before-commit writes. The proposals below are the *deltas*.

---

## Idea 1 (the main one): Replace the bespoke Phase-4 NL layer with an MCP server over the metric catalogue

**Proposal.** Instead of building our own chat box + Workers-AI query-plan generation + chart/citation rendering inside the portal, expose the metric catalogue as a small **MCP server** (a Cloudflare Worker speaking the Model Context Protocol, behind the same Access/JWT auth). It offers typed tools such as:

```
get_metric(metric_id, date_from, date_to, group_by?, daypart?, ...)
list_metrics()            → catalogue with definitions + versions
get_reconciliation_status(period)
```

Each tool validates arguments against the semantic catalogue (exactly what the Phase-4 server was already going to do), runs the server-compiled SQL, and returns numbers **with the same citation payload** (definition version, filters, freshness, reconciliation status).

The owner then asks questions from the **Claude app on their phone** (or any MCP client): the frontier model handles language understanding, tool selection, follow-ups, and prose; our server only ever does what it already does — serve validated, reconciled metrics.

**Claimed benefits:**
- Phase 4 shrinks from "build an NL product" to "wrap existing query endpoints in MCP tool schemas." Less code, fewer things to secure and maintain.
- A much stronger language model than free-tier open-weight Workers AI, at no model-hosting cost to us (the owner already has a Claude subscription).
- Available much earlier — usable shortly after Phase 2 (trusted KPIs) instead of deep in Phase 4.
- The trust boundary is *cleaner*: the model literally cannot request anything outside the typed tools. No query-plan JSON to validate from a model we host; the validation surface is per-tool argument checking.

**Known trade-offs / open questions for you:**
- The conversation happens in a third-party client (Claude app), not our portal — chat history lives with the model vendor, not in our audit log. Is that acceptable for *sales analytics only* data? (PII/payroll were already excluded from NL access by design.)
- Vendor coupling: MCP is an open protocol with multiple clients, but the practical UX today is Anthropic's clients. How bad is this coupling?
- Auth: MCP remote servers support OAuth; Cloudflare has first-class support for remote MCP servers with Access in front. Do you see a gap between "Cloudflare Access protects the portal" and "an MCP client can authenticate to the Worker" that we're underestimating?
- Does dropping the in-portal chat box lose anything important? (The generative tile board / "Ask-this-tile" UX from the original Phase 4 would be deferred or cut; charts would come back as data the client renders, or as simple chart images/links from our server.)
- Should the bespoke in-portal NL box remain a *later optional* phase rather than being deleted outright?

## Idea 2 (small): "Shadow mode" for Phase-5 forecasts

Borrow paper-trading's discipline for forecasting: when Phase 5 arrives, run the forecaster **silently** for several weeks — logging each prediction and, later, the actual — and only surface forecasts in the UI once they beat the naive weekday/daypart baseline on *forward* (out-of-sample, real-time) data, not merely in backtest. One paragraph added to the design doc; a small predictions-log table when the time comes.

**Question for you:** any reason this gate is wrong or insufficient?

## Idea 3 (note only): Commitment mandates for any future action-taking

If the portal ever takes real-world actions (e.g., auto-reordering stock from suppliers), gate them the way the trading platform gates live orders: an explicit, stored, versioned **mandate** (allowed suppliers/items, per-order and per-week spend caps), plus a trivially operable **kill switch**, plus the existing confirm-before-commit and audit trail. Not being built now — we only want the principle recorded in the doc so future specs inherit it.

**Question for you:** anything you'd add to the mandate pattern while it's cheap (one sentence in a doc)?

---

## What we are NOT asking about

- Whether to run the Vibe-Trading codebase for the restaurant (we won't — its machinery is trading-specific).
- Trading the restaurant's money (separate topic, separate project, deliberately not mixed with ops).
- Payroll/accounting (explicitly parked in the portal design).

## Summary of questions

1. Idea 1: sound simplification or false economy? Which trade-off above worries you most?
2. Idea 1: keep the bespoke in-portal NL box as a later optional phase, or delete it from the roadmap?
3. Idea 2: is forward shadow-mode + baseline-beating the right gate for showing forecasts?
4. Idea 3: anything to add to the mandate pattern now?
5. Anything else from the trading-platform world (risk limits, reconciliation discipline, monitoring) you'd import that we missed?
