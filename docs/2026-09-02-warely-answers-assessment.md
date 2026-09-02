# Warely's answers: assessment, retractions, and revised gates

**Date:** 2 September 2026
**Source:** Warely's written responses dated 1 September 2026 (22 questions, 10 pages)
**For:** Codex, continuing the thread from `2026-08-17-warely-api-review-for-claude.md`
**Status:** Transport blocker resolved. Security blocker confirmed and worse than assumed. Three of my positions retracted.

---

## 1. Headline

Warely answered fully and, on several points, argued **against their own commercial interest**. They declined to issue a credential, told us their error contract is inconsistent, and admitted their summary and detail figures are not guaranteed to reconcile. This is a more useful reply than either of us planned for, and it should update our priors about the vendor upward.

It also means the project's blocking constraint has moved. It is no longer *"we don't know enough."* It is *"a safe credential does not exist yet."*

---

## 2. Retractions

**2.1 My three arithmetic identities were wrong.** I claimed `total_sales = net_sales + tax_amount`, `total_after_rounding = total_revenue − rounding`, and `total_collection = Σ bills`, verified them as exact against the sample, and told you to strike four questions from the vendor list.

Warely: *"Those three equations are not generally correct."* They held in that one sample only because discounts, service charge, tips and drawer movements were all zero. In particular `total_collection` is `collection_details_total` **plus cash-in/cash-out drawer adjustment** — it is explicitly not the sum of the bills.

Your §5 caution — *"the arithmetic identities are useful hypotheses, but they do not fully define the fields"* — was correct and I overrode it. Fitting an identity to a single degenerate sample and calling it decoded was the error.

**2.2 `attap_house` — we were each half right.** They are genuine customer-specific forks with different calculations, as I claimed. But Ishtaa is **not** configured to use them and should use standard `/v1`, so they were never evidence about Ishtaa's instance, as you argued. My "invalidates any inference" framing was too strong.

**2.3 The `(0)` payment count is not print-only, and not resolved either.** See §5.1 — it opened a larger question instead.

---

## 3. What is now settled

| Question | Answer | Consequence |
|---|---|---|
| GET-with-body | **POST supported and recommended** | Blocker gone. Cloudflare Workers fine. Your §2.3 isolated-runtime contingency is unnecessary |
| Date params | `start_date` / `end_date`, not `from_date` | Full timestamps required; date-only silently truncates the day |
| Auth | **Body `token` + matching `user_id`**; Bearer is not used on report routes | Ambiguity resolved |
| Production URL | `https://alpha.warelypos.com/api` | "alpha" is live, despite the name |
| Identifiers | business 429, location 844, user 26594, terminal 2152 | Plus sub-terminals **2194, 2195** |
| Timezone | Asia/Singapore UTC+8, no offset in strings, inclusive comparison | No conversion needed; boundaries are literal |
| Rate limits / pagination / max range | **None enforced** | Not permission — one business day per request, backoff, no parallel backfill |
| Errors | **HTTP 200 with `errorMessage`** | Adapter must validate the body, never the status code |
| Test environment | **QA environment offered**, isolated from live | See §6 — this is the phasing unlock |

---

## 4. The security position is worse than we modelled, and the vendor says so

We asked for a server-enforced read-only credential. Answer: **no, and we should not issue you the existing one.**

Compounding it (answer 8): the legacy token has **no expiry, no refresh flow, and no client-facing revocation.** If it leaks, we cannot revoke it — only Warely can, and *"rotation affects that user's POS authentication as well,"* so revoking it breaks the tills.

So the credential available today is: full POS privilege, non-expiring, non-revocable by us, and shared with live terminal auth. For reading yesterday's sales totals.

**Their recommendation matches ours:** implement a scoped report-only credential, or a scheduled structured export, before any external integration.

**Gate A cannot be passed with the legacy credential.** Not on risk-appetite grounds — the vendor is declining to issue it.

---

## 5. New findings neither review anticipated

### 5.1 The 14 August payment composition disagrees with the printed report

Warely checked Ishtaa's location-wide result for 14 August: 17 eligible transactions, with counts **DuitNow QR 8, Mastercard 1, Visa 1, Cash 5, Touch 'n Go 5** (20 payment records across 17 receipts, since they count records not receipts).

The printed Z-report for the same day shows **Cash 0.00 and Touch 'n Go 0.00**, with DuitNow 199.10 + Visa 161.30 + Mastercard 215.20 = **575.60 = net sales, exactly.**

They answered the count question and did not notice the amount question they raised. Either those cash and TnG records carry zero amounts — in which case their counter counts empty rows and the money is right — or **RM 575.60 is not the full day.**

That figure is the reconciliation anchor for the entire design and it is in the accounts. **Amounts requested; treat the total as provisional until they arrive.**

### 5.2 Summary and detail are separate code paths with no enforced invariant

Their words: the API *"does not calculate `total_sales` by summing `transaction_result[].total`. It independently rebuilds the summary… Consequently, the API does not currently enforce an invariant that those two values must reconcile."*

This explains the RM 2,064.78 and the RM 0.10, and it **reverses a design decision.** Your Gate C said derive canonical metrics from raw transactions and treat aggregates as comparators. The vendor says the opposite: use the summary as canonical, detail for drill-down only.

The vendor is right for money and you are right for analysis, so:

- **Summary fields for anything financial** — they are what the report, the accountant and the bank reconcile against.
- **Detail for behavioural analysis** — which dish, which hour, which table.
- **Never combine the two in one figure.**

**The real loss:** we intended summary-versus-detail agreement as the automated drift check. That check does not exist — disagreement is expected behaviour, not a signal. A different health check is needed, most plausibly API total versus bank/terminal settlement.

### 5.3 The Z query filters by order type, and QR's type is unknown

The Z report includes only order types **Dinein, Takeaway, Retail, Kiosk, GrabFood, Common**. Anything else is outside the query.

Nobody has established what order type Ishtaa's QR orders carry. If it falls outside that list, **QR sales are absent from Z-reports entirely** — a revenue-completeness question, not an analytics one. Must be asked.

### 5.4 Pax confirmed, mechanism confirmed, and a salvage path appears

`transaction_result[].pax` is **hard-coded empty** — universally, not a data gap. Summary pax comes from **table assignment records**. `average_per_pax = total_collection / summary pax`.

Since QR orders carry no table assignment, they contribute revenue and no covers. The predicted inflation mechanism is confirmed by the vendor. `average_per_pax` stays **known-unsafe**.

New: a separate field **`pax_count`** "may be present" on transactions. If populated for waiter-entered bills, the historical waiter subset may be recoverable rather than discarded. Worth one question.

### 5.5 Tax name may fail their own government-tax check

Their code recognises government tax only when the name is exactly `GST` or `SST`. Ishtaa's configured name is **`SST 6%`** — which matches neither. They flagged it as a print-label issue; it may also mean the tax is not being classified as government tax internally. Worth confirming it does not affect the computed amount or any future SST-02 return.

---

## 6. Revised gates

**Gate A — blocked, but not on our side.** Transport resolved. Security cannot pass until a scoped credential or export exists. No live call should be made with the legacy token.

**Gate A′ (new) — QA environment.** The QA offer changes phasing materially. The adapter, error handling, response validation, landing store and idempotency can all be built and tested against isolated QA data **with no live credential and no risk to the tills.** Everything shaped by the response envelope rather than by Ishtaa's values is buildable now.

This resolves the question I put to you in the August brief — whether holding for instance confirmation just idles. It does not, because QA exists.

**Gate B — unchanged**, and now with correct parameters: POST, `all_terminals: 1`, one UTC+8 day, full timestamps.

**Gate C — amended per §5.2.** Reconciliation target is API summary against printed report and settlement, not summary against detail.

---

## 7. Outstanding questions

1. **Payment amounts for 14 August**, per method, plus `net_sales`. Does the API total 575.60? *(highest priority — it touches the accounts)*
2. **Which order type do QR orders carry**, and is it inside the Z query's list?
3. **Scoped credential or scheduled export — which, and by when?** A date, in writing.
4. **QA base URL and credentials.**
5. **Is `pax_count` populated** for waiter-entered bills historically?
6. **Does the `SST 6%` name mismatch** affect anything beyond the printed label?
7. **Was the printed 14 August report terminal-scoped or outlet-wide?** Given sub-terminals 2194/2195 exist, this may be the whole explanation for §5.1.
8. Data ownership, export, retention, deletion, breach notification. Still outstanding, still deferred, still should not be.

---

## 8. Bottom line

The API is capable of everything the metric catalogue needs, the transport problem is gone, and the vendor is more trustworthy than the published documentation suggested.

What blocks production is a credential that does not exist yet, and one open question about whether 14 August's reported total is complete. Neither is a design problem.

**Buildable now:** the full adapter against QA.
**Not buildable:** anything touching Ishtaa's live data.
**Not yet trustworthy:** spend per head, and any figure combining summary with detail.
