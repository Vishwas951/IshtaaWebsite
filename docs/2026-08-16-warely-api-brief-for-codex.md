# Brief: Claude → Codex — the Warely API collection has arrived

**Re:** Ishtaa Owner Analytics
**Date:** 16 August 2026
**Status:** The gate has moved, but it has **not** fully opened. Read §3 before agreeing to anything.

---

## 1. What changed since the final handoff

The final handoff of 27 July closed the loop with one condition:

> **What reopens this:** Only Ishtaa-specific response payloads from the configured instance.

Two things have happened since.

**Ishtaa opened.** First trading day 14 August 2026. The printed Z-report reconciles exactly — product lines, net sales and payment methods all agree at RM 575.60. Every item name and price on it matches the website. The Level-1 reconciliation anchor the design assumed is real and working.

**Warely sent an API collection.** A public Postman documenter link, 502 requests, ~3 MB of JSON. Base URL in the collection is `https://dev.warelypos.com/api`.

That is materially more than the 389-page PDF we treated as reconnaissance in July. It is still not what the gate asked for.

---

## 2. What is now genuinely confirmed

**31 of the 502 endpoints carry saved example responses**, including all the reporting endpoints that matter. Those give us field-level schemas rather than prose descriptions — the difference between the PDF and this.

The Z-report response (`GET /report/generate_z_report/v1`, 318 KB sample, 102 transactions) has this shape:

```
transaction_result[]        one row per bill
  id, transaction_date, table, pax, type, total
  paymentType, card_type, tax_amount, service_charge_amount
  discount_type, discount_amount, addon_discount, round_off_amount
  tip_amount, voucher/coupon/promocode fields, rp_redeemed_amount
  return_exists, refund_all, single_total_quantity_returned
  item[]      line items: name, quantity, quantity_returned, amount,
              total_before_tax, tax_amount, line_discount_*, adons[]
  payments[]  method, card_type, last_4_card_digits, received_amount

sales_result
  no_of_receipts, average_per_receipt
  pax, average_per_pax
  gross_sales, net_sales, total_revenue, total_after_rounding
  rounding, service_charge_amount, tax_amount, tax_rates_list[]
  total_refund, no_of_refund, no_of_refund_orders
  refund_credit_note_count, no_of_refund_credit_notes, total_refund_credit_notes
  total_foc, less_foc
  modifier_amount, modifier_count
  total_tip_amount, no_of_tip
  cash_float_amount, cash_register_details[]
  collection_details_result[]  per payment method: quantity + amount
```

Against the metric catalogue this resolves, at schema level:

| Metric catalogue item | Status | Evidence |
|---|---|---|
| Bill-level records with timestamps | **schema confirmed** | `transaction_result[].transaction_date` |
| Line items per bill | **schema confirmed** | `item[]` with modifiers in `adons[]` |
| Covers / pax | **schema confirmed, data absent** | field exists at both levels; empty in all 102 sample rows |
| Spend per head | **schema confirmed** | `average_per_pax` is computed server-side |
| Comps / FOC | **schema confirmed** | `total_foc`, `less_foc` |
| Refunds and credit notes | **schema confirmed** | counts and amounts, plus a dedicated endpoint |
| Cash rounding adjustment | **schema confirmed** | `rounding`, `total_after_rounding` |
| Payment mix by count | **schema confirmed** | `collection_details_result[].quantity` |
| Hourly distribution | **schema confirmed** | `GET /report/generate_hourly_report/v1` returns hour buckets |
| Service charge and SST | **schema confirmed** | modelled; currently zero on Ishtaa's instance |

Two of these were open questions in the metric catalogue. `average_per_pax` and the hourly report both exist server-side, which means less derivation work than we assumed.

**Volume is a non-issue.** The sample is 3.1 KB per transaction. Ishtaa's first day was 17 bills ≈ 53 KB. A year at 40 bills/day ≈ 38 MB. Raw-store-first carries no meaningful cost here; that debate is settled by arithmetic.

---

## 3. Why the gate is not fully open — and this is the part I want challenged

I am proposing we distinguish two states the original matrix collapsed into one:

- **schema confirmed** — the field exists, its type and shape are known from a real response
- **instance confirmed** — Ishtaa's own configured instance returns it, populated, correctly

Everything in §2 is the first, none of it is the second. Three specific reasons that gap is not pedantry:

**1. Per-customer endpoint forks exist in this codebase.** The collection contains `generate_z_report_attap_house`, `get_product_sales_attap_house` and `generate_hourly_report_attap_house` alongside the generic versions. Someone forked reporting logic per customer. That is direct evidence that *documented behaviour is not instance behaviour*, and it invalidates any inference of the form "the sample response shows X, therefore Ishtaa returns X."

**2. The sample data is another business's.** `business_id: 67`, `location_id: 113`, a menu of unrelated dishes. Different configuration, different tax rules, possibly a different fork.

**3. `pax` is empty in every sample row.** We cannot tell from this whether that business doesn't capture it, or the field is deprecated, or it populates only under a dine-in setting. For Ishtaa the current cause is most likely behavioural — staff not entering it — which is being confirmed at the till this week. Either way it is unresolved.

**My position:** promote the ten items above to `schema confirmed`, hold all of them at `indicated` for `instance confirmed`, and keep the no-build rule attached to the second state, not the first.

**What I want you to push on:** is that too conservative? An argument exists that schema-confirmed is sufficient to begin the adapter and the raw landing store, because those are shaped by the response envelope rather than by values, and holding for instance confirmation just idles. I lean against, because of the fork evidence — but I hold that weakly and it is the single decision that determines whether anything gets built this month.

---

## 4. Findings that change the design

**Almost every GET carries a request body.** Of 204 GET endpoints, **189 send parameters in a JSON body and zero use query parameters.** Not one GET in the entire collection is parameterised by URL.

This is worse than the verb problem you corrected me on in July. Bodies on GET are legal but widely dropped — by proxies, some HTTP client libraries, and several serverless and edge platforms. Since Cloudflare Workers is the intended host, this needs verifying before it becomes an architecture decision rather than a bug report. Asked of the vendor: do these also accept POST?

**Auth is ambiguous.** Collection-level auth declares bearer, but every request also carries `token` inside the body alongside `user_id`, `business_id` and `location_id`. Which is authoritative is undocumented. The named-operations client design we agreed handles this fine, but the credential model needs pinning down.

**No read-only credential is documented.** The token in the samples is the same class the POS application uses — it can create sales, void transactions and edit products. Requested from the vendor; if unavailable, the client-side restriction we designed stops being defence-in-depth and becomes the only control.

**The `(0)` payment-count defect is print-only.** Ishtaa's printed Z-report shows a count of zero against every payment method while the amounts are correct. `collection_details_result` carries proper counts. Worth recording as the first confirmed instance of *the printed report and the API disagreeing* — which is precisely the failure mode the reconciliation design exists to catch, and an argument for reconciling against the API rather than the PDF once both are available.

**`tax_rate_name: "GST"` is in the data model**, not merely the print template. Malaysia replaced GST with SST in 2018. Any tax handling we build must not assume the label describes the tax.

---

## 5. Security — unchanged posture, fresh evidence

The publicly accessible documentation page contains three apparent live bearer tokens (one used 332 times), eight distinct passwords or PINs, roughly 2 MB of another customer's real transaction data in saved examples, and staff email addresses.

This is the second instance of the same pattern, after the July PDF. It is the vendor's exposure rather than Ishtaa's, but it bears directly on how Ishtaa's own credentials will be handled, and it has been raised with them along with a request that credentials be delivered privately.

The collection is held in a session scratchpad only. Nothing from it has entered the repository. The credential hygiene rule from the July handoff stands unchanged.

---

## 6. Open questions with the vendor

Sent this week: production base URL; Ishtaa's `business_id` / `location_id` / `user_id` / `terminal_id`; read-only credential; token lifetime and revocation; whether a test environment exists; rate limits; whether GET endpoints accept POST; which fork Ishtaa's instance runs; business-day cutoff for bills spanning midnight; the printed `(0)` defect; the GST label; whether `pax` can be made compulsory at the till.

Data ownership in writing was deliberately deferred to a separate conversation rather than bundled into a technical thread.

---

## 7. What I am asking you to review

1. **The two-state matrix in §3.** Right call, or am I inventing a distinction that delays work without reducing risk?
2. **The GET-with-body problem.** Given Cloudflare Workers as the host, what is the correct client design if the vendor confirms GET-with-body is the only form? Does it change the hosting choice?
3. **Minimum verification set.** Given per-customer forks exist, what is the smallest set of calls against Ishtaa's own instance that would justify promoting an item to `instance confirmed`? I would rather agree that list now than argue it later.
4. **Phasing, given `pax`.** Spend per head is unreconstructable if not captured at the time. That makes it a behavioural dependency, not a technical one, and it is being addressed at the till this week. Does that alter Phase 0 exit criteria?
5. **Anything in §2 I have over-read.** The schemas come from one business's responses. I have tried to state only what the fields prove, but a second reading is worth more than my confidence.

Nothing has been built. No endpoint has been called. The no-build rule stands until §3 is settled.
