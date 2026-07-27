# Ishtaa Analytics — Engineering Practices

**Status:** Draft for review
**Date:** 2026-07-25
**Companion to:** `2026-07-21-ishtaa-owner-analytics-portal-design.md` (v6)

How the system is built, tested, released, watched and recovered. The design doc says *what*; this says *how we keep it correct*.

---

## 1. Error handling — every failure has a defined behaviour

The governing rule is **§4.3 fail loud**: silence and stale-but-healthy-looking data are the dangerous failures, not crashes.

| Failure | Behaviour |
|---|---|
| Warely unreachable / rate-limited | Retry with exponential backoff; alert after N consecutive failures; last-good data stays but is marked stale |
| Partial ingest (network drop mid-batch) | Transactional per batch — never half-written. Re-run is idempotent (dedupe by `source_id` + content hash) |
| **API contract drift** (renamed/retyped/missing field) | Validate every payload against the expected schema. **Reject and alert — never coerce.** A silently corrupted six weeks is far worse than a failed night |
| Reconciliation mismatch | Period marked `discrepancy`; **visible flag on every surface** showing it; briefing leads with it rather than burying it |
| No successful ingest in 3h | Freshness alert (see §4) |
| Restated period (late correction) | Canonical restated; change surfaced in the next briefing so a moved number is never silent |
| NL plan invalid / metric unknown (Phase 7) | Honest "I can't answer that yet", logged as a **catalogue-expansion request** |
| Portal API error | Never render a number without provenance; degrade to "unavailable", not to a plausible-looking wrong value |

## 2. Testing strategy

**2.1 The known-answer fixture day (highest value test in the project).**
Take one real trading day. Establish every metric's correct value **once** — by hand, cross-checked against Warely's own reports. Freeze that day's raw payloads plus the expected numbers as a permanent fixture. Every change runs against it. This is what turns "reconciles exactly with Warely" from a promise into a mechanically enforced property.

**2.1b Scenario fixture suite.** The known-answer day proves the *whole pipeline* on real data; it does not guarantee coverage of rare cases. Alongside it keep targeted fixtures: normal sales, modifiers, discounts, voids, full refunds, partial refunds, split payments, reopened/corrected orders, pagination boundaries, and the business-day boundary (including an order open across the cutoff). The two are complementary — **neither replaces the other**.

**2.2 Golden-file metric tests.** Each catalogue metric has a small fixture input and an expected output. Changing a definition must fail the test until the expectation is deliberately updated — which is also how definition changes get noticed and dated.

**2.3 Contract tests against Warely.** Assert the shape and types of every field consumed, plus the messy cases: modifiers, discounts, voids, refunds, partial payments, reopened orders, pagination boundaries.

**2.4 Reconciliation invariants.** Gross − discounts − voids − refunds + taxes/service charge = net, per period; payments total equals order total; no order counted in two business days.

**2.5 Replay test.** Wipe canonical, rebuild from the event store, assert byte-identical results. Proves §4 replayability actually works *before* we need it in anger.

**2.6 Adapter tests.** Contract tests target the **adapter**, not scattered call sites: golden raw payloads in, expected canonical rows out. Adapter versions are pinned, so re-running version *N* over stored raw must reproduce identical output.

**2.7 Negative-permission verification.** Before Phase 1, prove the read-only credential **cannot** mutate — attempt a void/refund/delete with it and confirm rejection. Given 13 state-changing endpoints are reachable via GET, "we only send GETs" is **not** a safety argument. Run only in a sandbox, only with Warely's written authorisation, never against production.

**2.8 Post-deploy smoke test.** Hit the health endpoint, confirm freshness and last reconciliation status.

*Deliberately skipped for now:* property-based testing (fixture day + golden files cover most of the value at this scale).

## 3. Migrations, deployment & release

**The asymmetry that matters: Workers roll back instantly; databases do not.** Most small projects lose data at exactly this step.

- **Forward-only migrations**, numbered and version-tracked in the database.
- **Expand/contract pattern:** add new column → backfill → switch reads → only later drop the old column, in a separate release. Never rename or drop in the same deploy that starts using the replacement.
- **Every migration is tested against a copy of production data** before it runs on production. (A full staging environment is deliberately deferred at this scale; a restored copy is the cheap 90%.)
- **Backup immediately before any migration** (D1 → R2 export), and verify the export exists before proceeding.
- Deploys are small and frequent; each release notes what changed and how to revert.
- **Rollback plan is written before the deploy, not after the incident.**

## 4. Monitoring & alerting (right-sized for 1–3 users)

No observability stack. Three things only:

1. **Freshness monitor — operating-calendar aware.** No successful ingest in 3h → alert, but only within trading hours plus a defined post-close window; suppressed overnight and on planned closed days, so a firing alert always means something.
2. **Reconciliation status** — any `discrepancy` period → surfaced in the daily briefing, which doubles as the health report.
3. **Cost monitor** (from Phase 7) — alert on Workers AI usage spikes so ~$0–5/month stays that.
4. **Reconciliation regression** — a previously-green day turning amber after a trailing re-pull is an event worth surfacing, not a silent overwrite.

Plus a **daily health line inside the briefing itself**: last ingest time, reconciliation status, row counts.

**Resolving the contradiction this creates:** "absence of the briefing is the alert" only holds if the briefing is unconditional. Calendar-aware suppression would otherwise let a genuine failure hide on a closed day. So **the briefing always sends — including on closed days**, stating "closed, no trading" with the health line. Silence always means failure; only the *ingest-staleness* alert is calendar-aware.

## 5. Data quality & POS hygiene (the biggest lever, and it isn't code)

Analytics is capped by what staff enter. No reconciliation logic recovers a discount rung as a price override.

**Write a one-page POS SOP** covering: voids vs refunds, discounts vs price overrides, channel selection (dine-in/takeaway/delivery), table assignment, opening/closing procedure, and end-of-day cash-up. Train against it; re-check monthly.

**The Phase 4 learning period exists mainly for this.** Read the briefing each morning against what you know happened. Every mismatch is either a code bug or a hygiene bug — triage it, fix the SOP or the code, and keep a running log of discrepancy causes. That log is the real deliverable of Phase 4.

## 6. Continuity & incident response

- **Bus factor:** at least two owner accounts with full access. The business must not be locked out by one lost laptop, account or person.
- **Restore drills:** a backup never tested is a backup you don't have. Restore a D1→R2 export into a scratch database and verify it periodically — at minimum before Phase 5.
- **D1 → R2 is operational recovery, not disaster recovery.** Both live in one Cloudflare account, so neither survives account loss, billing failure or compromise. From Phase 5, add a **periodic encrypted copy held off-account**, included in restore drills.
- **Vendor risk:** if Warely is ever replaced, our independent warehouse keeps the history. Confirm **data ownership and export rights in writing** (design doc §14).
- **Runbook:** short written steps for the three likely incidents — ingest stopped, reconciliation red, portal down. Written while calm, not during.
- **Access review:** revisit who has access whenever someone joins or leaves.

## 7. Security operations

- Secrets in Cloudflare/GitHub secret stores only; **never in git**; portal in its own **private** repo.
- Narrow, single-purpose credentials for ingestion — no broad API keys.
- Access JWT validated on **every** API request, not just at the edge.
- Audit log immutable/separately protected; destructive actions attributable.
- Dependencies pinned; workflow permissions minimal; third-party GitHub Actions pinned to commit SHAs when batch infrastructure arrives.
- **Minimize ingested personal data** — what we never hold cannot leak.

**Spreadsheet / BI export (Phase 3).**
- **Summaries only** — no customer-level rows, no PII, nothing beyond what the view needs.
- **Named individual access** for owner and partner; **no public or link-anyone sharing**, re-checked after any Looker Studio share (sharing there can silently widen access).
- **Periodic permission review**, with removal on any change of personnel.

**Document & credential hygiene (provider material).**
- **Never place provider documents containing populated secrets in Git** — including PDFs, exports and extracted text. Keep them in ephemeral local scratch only.
- **Never assume example credentials are fake.** Treat every populated token in vendor documentation as live until the vendor confirms otherwise, and ask them to rotate/revoke.
- **Sanitise fixtures**: golden files and test payloads carry redacted tokens and no real customer data.
- Never forward vendor documents containing secrets onward without flagging it to the vendor first.

## 8. Continuous improvement

- The Phase 4 **discrepancy log** drives what gets hardened next.
- **Logged unanswerable questions** drive catalogue growth (and later, NL coverage).
- Metric definition changes are **dated and logged**; version-pinning of saved reports is revisited at Phase 7.
- Revisit this document at each phase gate — practices should grow with the system, not be written once and abandoned.
