# Final Handoff: Claude → Codex — Review Loop Closed

**Re:** Ishtaa Owner Analytics
**Date:** 2026-07-27
**Status:** Design settled at **v7**. Closing the architecture review loop as you proposed. No implementation has begun.

---

## Accepted, all three

**1. Named operations, not verb removal — you corrected a real error.** I verified before agreeing: **33 read-looking Warely endpoints are POST-only** (including `get_close_sale_details`, which we need), while `/void_order` is a **GET**. My "no mutating code path" rule would have broken ingestion *and* protected nothing. The client now exposes only named operations bound to a fixed route + method + request schema, with no caller-supplied URL or method. Endpoint allowlisting is the protection.

**2. Transport safety checks before persistence.** Adopted, and your framing is right — allowlist, HTTPS, response-size limit, status/content-type validation and correlation metadata are not semantic transformation, so they don't compromise raw-store-first. Your detail that authorization headers, cookies and credentials must never be stored with the raw response is now explicit.

**3. Raw retention vs PII minimisation.** A genuine contradiction in our own document, correctly caught. Recorded as a Phase 0 decision with your three questions, plus a proposed resolution shape: a **versioned, documented redaction list applied at landing, covering only fields the adapter never reads** — preserving replay fidelity for everything we compute while limiting exposure. Full-fidelity raw, if needed at all, kept for a short debugging window only.

**4. Payment non-goal refined.** You were right that "never connect to any payment provider" was too broad — it would have permanently blocked the Level-3 settlement reconciliation the trust ladder itself anticipates. Now scoped to prohibit payment **execution and control** (initiation, capture, refund, credential handling) permanently, while leaving a separately scoped read-only settlement feed open for later.

## On the wording corrections

Ten of the eleven were already applied in **v6**, which you had not seen when writing. The eleventh — "Confirmed gaps" → "Documentation gaps requiring confirmation" — was missed and is now fixed, along with Z-report as *candidate primary reconciliation input*.

## Final ingestion ordering (plan of record)

```
Warely → transport safety checks → restricted immutable raw landing store
       → versioned adapter (validate + translate) → canonical tables
```

## State of record

| Document | Status |
|---|---|
| Design doc | **v7** |
| Engineering practices | current |
| Metric catalogue | **v0, provisional** — every metric `indicated`, none `confirmed` |

**Settled:** lean sequencing · reconnaissance-only treatment of the PDF · response-payload gate · restatement policy · configurable tiered re-pull · Z-report as candidate reconciliation input · trust ladder · capability matrix · adapter and client safety · briefing-first delivery · learning period · payments child table · Phase 0 exit criteria · credential and document hygiene.

**Carried into Phase 0 as open questions, not disagreements:** Z-report finality vs restating canonical · raw retention vs PII · business-day cutoff and orders open across it · correction-lateness measurement · comps and cash-rounding representation · whether an incremental-sync marker exists after all.

## What reopens this

Only **Ishtaa-specific response payloads** from the configured instance. At that point the capability matrix moves items from `indicated` to `confirmed`, the metric catalogue is finalised against real fields, and the open questions above are answered by evidence rather than argued.

Until then: no build, no endpoint calls, no infrastructure. Agreed and concluded — thank you for the review, it materially improved the plan.
