# Review Request — Ishtaa Owner Analytics Portal

## What this is
This is a design/architecture plan for a data-analytics portal for **Ishtaa**, a single South Indian fusion restaurant in Bandar Mahkota Cheras, Selangor, Malaysia. We'd like a **critical, adversarial second opinion** on the plan below. Please don't just validate it — actively hunt for flaws, risks, wrong assumptions, over-engineering, missing pieces, and cheaper/simpler/better alternatives.

## Context you need (the plan assumes all of this)
- **One restaurant, pre-opening** (opens in weeks). No historical operational data exists yet.
- **POS is Warely POS** (Singaporean, new in Malaysia). We have permission to pull data via their API for free; fees only apply if we *create* resources through their API (we intend to be read-only). We do **not** have their API docs yet — they're coming soon.
- **Audience: 1–5 owner users.** Not a multi-tenant SaaS. Currently everything is run in Excel / Google Sheets / Docs / PDFs.
- **Strong cost constraint:** target ~$0–5/month infrastructure. Prefer free/open-weight models on free tiers. No self-hosted GPU, no paid SaaS per-seat.
- **Builder:** the whole thing will be implemented by an AI coding agent (Claude Code) working with the owner. The owner is technically literate but not a professional software engineer.
- **The existing website already runs on Cloudflare** (Workers/Pages).
- **Regulated output** (Malaysian payroll: EPF, SOCSO, PCB, EIS; financial statements: P&L, cash flow, income statement, balance sheet) is explicitly **assist-only** — a licensed professional reviews and signs off before anything is filed. The system must never act as a licensed accountant/tax advisor.

## Specific things we most want you to pressure-test
1. **Architecture** — is "Cloudflare-native serverless (Workers + D1 + R2 + Access + Workers AI) with a nightly GitHub Actions job for heavy Python" the right call for this scale, or is a tiny VPS actually simpler/safer? Any gotchas with D1 limits, Workers AI quality for text-to-SQL, or the GitHub Actions cron approach we're underestimating?
2. **The natural-language "ask your data" layer** — we plan to have an open-weight LLM generate **read-only SQL** against a locked schema (allowlist of tables/columns, parsed & validated SQL, read-only binding, row limits, timeouts), never letting the model compute numbers itself. Is this guardrail set actually sufficient to prevent SQL injection, data exfiltration, or wrong-but-confident answers? What are we missing?
3. **"Stored state, not model memory"** — for regulated maths we keep statutory rates and user templates in effective-dated config tables (edited via confirm-before-commit), and the LLM never "learns" from chat. Is this the right pattern? Any failure modes?
4. **Security** — Cloudflare Access (email OTP / Google OAuth + MFA) so we store no passwords at all; failed-login alerts; typed-confirmation + 14-day restorable bin for destructive actions; secrets never in git. Holes?
5. **Cost realism** — is the $0–15/month estimate across all phases realistic, or are there hidden costs (Workers AI overage, D1 scaling, egress, etc.)?
6. **Phasing** — is the 6-phase sequencing sensible? Anything mis-ordered, or something we're building too early / too late?
7. **Malaysian statutory approach** — treating EPF/SOCSO/PCB/EIS as config-driven deterministic rules with professional sign-off — reasonable, or are there specific compliance pitfalls we should design for now?
8. **Anything missing, over-engineered, or genuinely risky** that we haven't flagged.

Please be specific and concrete. If you think a whole component is unnecessary, say so. If you think we're under-estimating a risk, name the scenario.

---

# THE PLAN (design doc as written)

# Ishtaa Owner Analytics Portal — Design Doc

**Status:** Draft for review
**Date:** 2026-07-21
**Author:** Vishwas + Claude (brainstorming session)
**Scope of this doc:** North-star design for the whole platform, with **Phases 0–1 detailed to build-ready depth**. Phases 2–4 and Future are captured at roadmap level and will each get their own spec before they are built.

---

## 1. Summary

A private, authenticated web portal on the Ishtaa domain where the owner(s) get analytics, reporting, and a natural-language "ask your data" interface over the restaurant's own operational data — starting with POS sales and growing as more data sources connect. The portal deliberately keeps its own copy of the raw data so the analysis is not limited to the POS's stock reports.

The portal **assists**. For anything regulated (payroll, statutory contributions, financial statements) it formats and calculates to help a human; a **licensed professional reviews and signs off** before anything is filed. The portal is **not** a licensed accountant or tax advisor and never presents statutory output as authoritative.

## 2. Goals

- Give owners analysis and visualisations well beyond stock POS reports, from data we own and accumulate.
- A natural-language box that turns plain English into a real chart **rendered onto the dashboard**, with the query shown as its citation, plus a text summary in the box.
- Save reusable report presets, invokable by slash command (e.g. `/morning`).
- Demand/supply forecasting once enough history exists.
- Assist with payroll and Malaysian statutory calculations (EPF, SOCSO, PCB, EIS) and financial statements (P&L, cash flow, income statement, balance sheet) — as reviewable drafts.
- Ingest files (receipts, spreadsheets, PDFs, images) to fill gaps the POS can't, with human review before anything is committed.
- Excellent on mobile — owners are often away from a laptop.
- Cheap to run (~$0–5/month), using open-weight models on free/low tiers. No self-hosted GPU.
- Robust security appropriate to data-level access.

## 3. Non-goals (explicitly out of scope, now)

- Not a full accounting/tax authority — a professional signs off (see §11).
- No Tableau-style drag-and-drop chart builder. Standing dashboards + NL-generated tiles cover ~90% of the value.
- No self-hosted LLM / GPU infrastructure.
- No real-time streaming. Periodic refresh (hourly/daily) is sufficient.
- No WhatsApp interface yet (Future).
- No multi-outlet UI yet — but the data model is outlet-aware from day one so it is cheap to add later (Future).
- No sidebar section for a capability whose data we don't yet have (see §4.1).

## 4. Core principles

These are the rules that keep the system simple, safe, and durable. They are not optional flavour; they shape every later decision.

### 4.1 Data-driven sidebar
A capability earns a sidebar slot **only once its data exists**. No empty "Marketing"/"Operations" rooms built on promises. New data source connects → new slot appears. The department→feature nesting *pattern* and the schema are designed to accommodate all future sections, so **adding** one later is a small job — but we do not **build** empty ones today.

### 4.2 The system's "memory" is explicit stored state, never model self-training
The language model does **not** learn from chat or retrain itself. Everything the system "knows about how you work" lives in **stored, versioned, auditable state** it re-reads every time:
- **Statutory rates & rules** → effective-dated config tables (see §6). Telling the NL box "SOCSO changed to X from July 2026" is a confirm-before-commit write to that table with an effective date and audit entry. Every later calculation reads current config.
- **How you run payroll / a report** → saved templates (fields, formulas, columns). Re-run monthly by changing inputs; the recipe is replayed deterministically, so it can't drift or "get dumb."
- **Statement formats** (P&L / CF / IS / BS to Malaysian standards) → stored mapping templates (which accounts roll into which line). Owner supplies a sample once; the structure is stored; the model only *maps new transactions into it*, with confirm-before-commit.

The NL box is the friendly way to edit the rulebook and templates. The source of truth is stored data — auditable and safe — not model weights.

### 4.3 The LLM is the interface, not the maths
The model turns English into a **read-only query** and writes one-line captions. The **database does the arithmetic**, a chart library draws it, deterministic code does forecasting and statutory maths. This is what keeps the system cheap and non-hallucinating.

### 4.4 Confirm-before-commit (global)
Any write that changes stored data passes an explicit confirmation:
- **Destructive/permanent** (delete records, purge): type an exact confirmation phrase (GitHub-style) → record goes to a **14-day bin**, restorable to prior state, before permanent deletion.
- **Consequential** (OCR import, rate/template change, payroll commit): single explicit confirm step showing exactly what will change.
- **Reads**: never gated.

### 4.5 Assist, don't advise
Regulated output is labelled "draft for your accountant/professional." The portal is not a licensed accountant or tax advisor.

## 5. Architecture (Option A — Cloudflare-native serverless)

Chosen for: lowest cost, least ops, builds on the Cloudflare stack the site already runs on, scales from zero.

```
                    ┌─────────────────────────────────────────────┐
                    │                CLOUDFLARE                    │
  Warely POS API ──▶│  Cron Worker (ingest, hourly)                │
                    │        │                                     │
                    │        ▼                                     │
                    │      D1 (SQLite warehouse: raw + summary +   │
                    │           config + audit + bin)              │
                    │        ▲            ▲                        │
   Owner (mobile /  │        │            │                        │
   desktop)  ──────▶│  Pages portal ── Worker API ── Workers AI    │
                    │  (behind Access)   (text-to-SQL, captions)   │
                    │        │                                     │
                    │      R2 (uploaded files: receipts, sheets)   │
                    └────────┼─────────────────────────────────────┘
                             │  nightly
                    ┌────────▼─────────────────────────────────────┐
                    │  GitHub Actions "batch brain" (Python)        │
                    │  forecasting, menu-engineering recompute,     │
                    │  OCR/file parsing → writes results to D1      │
                    └───────────────────────────────────────────────┘
```

**Components**
- **Ingest** — Cloudflare Cron Trigger fires a Worker (hourly) that calls the Warely API, normalises, and **idempotently** appends raw line items to D1 (dedupe by order id). Read-only against Warely (no "create" calls → no Warely fees).
- **Warehouse (D1)** — accumulating SQLite database; owns the raw data so analysis isn't capped by POS stock reports. Restaurant volumes are tiny for SQLite (years of headroom).
- **Portal (Cloudflare Pages)** — static, mobile-first SPA behind **Cloudflare Access**. Loads dashboards from D1 via a Worker API.
- **Worker API** — serves dashboard data, handles the NL ask flow, enforces guardrails, writes with confirm-before-commit.
- **Workers AI** — runs an open-weight model on Cloudflare's free/low tier for text-to-SQL + captions. No self-hosting.
- **R2** — object storage for uploaded files.
- **Batch brain (GitHub Actions)** — a scheduled Python job (cron) that runs the heavy work Cloudflare isn't suited to: retrain/refresh forecasts, recompute menu-engineering and period aggregates, parse uploaded files/OCR. Writes results back to D1. Minutes-metered but free at our scale (private repo: 2,000 free Linux min/month; our job ≈ a few min/night). *Caveat: GHA cron can drift a few minutes under load — fine for nightly batch, which is all we use it for.*

**Why the split:** Workers are ideal for short, instant tasks (serving pages, answering a typed query in <1s) but are CPU/time-limited and don't run a full Python data-science stack. Cloudflare = live front; GitHub Actions = nightly batch brain.

## 6. Data model (key tables)

Every fact table carries `outlet_id` from day one (single value now; enables multi-outlet later with no repaint).

- **Raw (append-only):** `orders`, `order_items` (item, qty, unit price, modifiers), `payments` (type, amount), `tables`, ingest timestamps. Dedupe by source id.
- **Summary (recomputed by batch brain):** period aggregates, menu-engineering scores, forecast outputs.
- **Config (effective-dated, versioned):** statutory rates (EPF/SOCSO/PCB/EIS), item costs/margins, payroll templates, statement mapping templates. Every row has `effective_from` + audit link. Calculations always read the row current for the relevant date.
- **Audit log:** who changed what, when, old→new value — for every config/template/destructive action.
- **Bin:** soft-deleted rows with `deleted_at`; purged after 14 days; restorable to prior state.

## 7. Models & algorithms

Mostly classical and cheap. The model only does the interface.

- **Sales & revenue** — SQL aggregations + descriptive stats. No ML.
- **Menu engineering** — formula: each dish scored on popularity × profit margin → star / plowhorse / puzzle / dog. Needs item cost inputs.
- **Demand forecasting (graduates with data):**
  - Weeks 0–~12 (cold start): day-of-week + daypart seasonal averages, moving averages / exponential smoothing. Honest baselines only.
  - Then: classical time series (Holt-Winters/ETS, or Prophet).
  - Later, if it earns its keep: gradient-boosted trees (LightGBM) with features (day-of-week, holidays, weather, promos) for per-item demand.
- **Statutory & payroll maths** — deterministic rules engine reading effective-dated config. Never model-improvised.
- **NL "ask"** — open-weight LLM does **text-to-SQL only**, against a locked read-only schema. Guardrails: read-only binding, table/column allowlist, SQL parsed & validated (reject writes/DDL), row limit, timeout. Model never computes numbers; it writes the query, adds a one-line caption.
- **Router** — trivial rules: "predict/forecast" → forecasting service; "show/compare/trend" → text-to-SQL; menu engineering → standing computed view. No AI picking AI.

## 8. UI / UX

- **Mobile-first**, fully responsive; owners often away from a laptop.
- **Collapsible left nav** (Claude-style toggle). Collapsed → tiles reflow responsively and **stay interactive**.
- **Nested sidebar** (department → feature), **data-driven** (§4.1). Clicking a leaf loads that dashboard into the main area — no app-juggling.
- **Tiles**: standing dashboard tiles + NL-generated tiles share one board. Pinnable, arrangeable.
- **Tile zoom**: click a tile → grows into a floating modal, background visible but blurred. Modal has an **"Ask"** button.
- **Ask-this-tile hand-off**: clicking "Ask" collapses the modal and attaches that chart as a **highlighted context chip** above the NL input (WhatsApp reply style). Follow-up questions are semantically scoped to that chart's topic and data until dismissed.
- **NL ask box**: gives the **text summary + citation** in-box; the chart lands on the board. **Draft persistence** — typed text survives accidental page close (localStorage) until sent or cleared.
- **Presets + slash commands**: save a set of tiles/metrics as a named preset; invoke by `/name` (e.g. `/morning` → morning briefing). Editable, deletable.
- **`i` tooltips** on metrics/tiles for definitions and context (placement decided per dashboard during build).
- **Export**: tiles/boards/reports to PDF, CSV, XLSX.
- **Typography**: body = **Inter**, letter-spacing −2%; H1/H2 = **Inter Tight**, letter-spacing −4%.

## 9. Security & auth

- **Auth via Cloudflare Access** (email OTP and/or Google OAuth) + **MFA** at the identity provider. **No password database stored by us** — nothing to leak. (If a password login is ever added, passwords are salted + hashed one-way; only hashes compared — never stored in plaintext.)
- **Failed-login handling**: repeated wrong attempts flagged; owner notified with time, device, location, "was this you?"; after a threshold, step-up verification (OTP to mobile/email) required.
- **Secrets** live in Cloudflare/GitHub secret stores, never in git. Repo is private. `.gitignore` enforced.
- **Destructive-action guardrails**: typed-phrase confirm + 14-day restorable bin (§4.4).
- **Least privilege**: NL query path uses a read-only DB binding; writes go through a separate, confirm-gated path.

## 10. Phasing roadmap

| Phase | Contents | Gate |
|---|---|---|
| **0 — Foundations** *(build first, pre-data)* | Ingest pipeline (Cron Worker → Warely → D1, `outlet_id` in schema); security/auth (Access + MFA, failed-login alerts, secrets hygiene, private repo); confirm-before-commit machinery + 14-day bin + audit log; config/template infrastructure; portal shell (mobile-first, collapsible nav, Inter/Inter Tight, NL-box draft persistence). | Warely API docs confirmed. |
| **1 — Core analytics MVP** *(once sales flow)* | Sales & revenue dashboards; menu engineering; NL ask → generative tiles + text summary + citation; tile zoom modal; Ask-this-tile context; presets + slash commands; exports; `i` tooltips. | POS sales flowing to D1. |
| **2 — Forecasting** | Demand/supply forecasting (baselines → classical → boosted) via batch brain. | ~2–3 months history. |
| **3 — Documents in** | Upload images/PDF/xlsx/csv/docs → parse/OCR → human-in-the-loop review → populate D1 (R2 storage). Unlocks cost data. | Phase 1 stable. |
| **4 — Finance & HR** *(regulated)* | P&L / cash flow / income statement / balance sheet; staff hours; payroll with EPF/SOCSO/PCB/EIS — deterministic rules engine, drafts for professional sign-off. | Phase 3 cost data + EPF/SOCSO portal screenshots. |
| **Future** | Multi-outlet compare UI (2 → up to 4–5); WhatsApp interface (charts as PNG + text). | Separate spec each. |

**The written spec details Phases 0–1 to build-ready depth. Each later phase gets its own spec before it is built.**

## 11. Dependencies, risks & open questions

- **Warely API (blocking Phase 0 detail):** confirm the *read* endpoints expose per-item line items, timestamps, modifiers, voids/refunds, payment types, table ids; confirm external-server pulls are permitted; confirm "read is free, create incurs fees" in writing. Exact Phase-1 sidebar leaves are **provisional** until these docs arrive.
- **Cost data:** profit/margin/P&L need cost inputs (recipe COGS + expenses) the POS doesn't hold — arrives via Phase 3 ingestion. Revenue and food-cost-margin (with item costs) come sooner.
- **Regulated output:** EPF/SOCSO/PCB/EIS and statement structures are statutory. Built as a config-driven rules engine, labelled "draft for professional review." **A licensed professional signs off before any filing.** Not investment/tax advice.
- **OCR accuracy:** never 100% → confirm-before-commit review on every extraction.
- **EPF/SOCSO screenshots:** owner to provide once, at Phase 4 build time, to match exact fields.

## 12. Cost estimate

Target ~$0–5/month:
- Cloudflare Workers/Pages/D1/R2/Cron/Access — free tier covers this scale; small overage possible as data grows.
- Workers AI — open-weight model on free/low tier for our query volume.
- GitHub Actions — within free minutes.
No GPU, no VPS, no per-seat SaaS.

## 13. Success criteria

- Owner logs in on a phone and, within seconds, sees standing dashboards for the metrics they care about.
- A plain-English question renders a correct, cited chart onto the board and a text summary in the box.
- `/morning` returns the saved briefing in one command.
- No destructive action is possible without typed confirmation; deleted data is restorable for 14 days.
- Statutory/payroll figures are produced as clearly-labelled reviewable drafts, reading current effective-dated config.
- The system's behaviour (rates, templates) is editable via the NL box and auditable — and does not degrade over time.
