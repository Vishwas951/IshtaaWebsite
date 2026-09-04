# Review request: the Warely credential specification, before it is sent

**Date:** 3 September 2026
**For:** Codex
**Decision at stake:** Warely has offered to issue a credential and asked us to specify it. **Their developer will configure from our message literally.** One shot; changes later mean a new request cycle.

---

## 1. What changed since the last exchange

**Warely answered all 22 questions** (1 September, 10 pages) and were unusually straight — see `2026-09-02-warely-answers-assessment.md`. Headlines:

- **Transport blocker gone.** POST is supported and recommended. Cloudflare is fine.
- **They refused to issue the legacy token**, unprompted, on the grounds we'd raised: no report-only scope, no expiry, no client-side revocation, and rotation logs out the tills.
- **They offered a QA environment** and, on a follow-up call, **offered to issue a proper credential** if we specify what we need.

**The reconciliation is done, without any API.** All 17 daily Z-report PDFs plus the bank and Touch 'n Go statements gave a complete revenue picture for 14–30 August: **RM 10,222.00 net, 192 receipts, 13 of 17 days reconciling to the sen.** Item-level sales for all 58 dishes extracted and tied exactly to RM 10,228.00 gross.

**This matters for the review:** the API is now a convenience upgrade, not a capability unlock. Everything financial is already obtainable manually. That should discipline how much risk we accept to get it.

---

## 2. A correction I owe you

In the last round I reported *"the same problem across card schemes — POS Visa over-recorded RM 194, MyDebit under RM 214, roughly cancelling"* and filed it alongside the Touch 'n Go misclassification as a vendor defect.

**That was wrong, and the period-total framing caused it.** Day-by-day, **10 of 13 settlement days match perfectly, scheme by scheme.** Only three individual transactions differ, and each solves to the sen from both directions using the observed fee rates (Visa/Mastercard 0.80%, MyDebit 0.35%):

| Date | POS recorded | Actually settled | Amount |
|---|---|---|---:|
| 18 Aug | Mastercard | MyDebit | 34.80 |
| 21 Aug | Visa | MyDebit | 128.40 |
| 27 Aug | Visa | MyDebit | 53.70 |

All three move **into** MyDebit, never out. That is textbook **co-badged card routing** — a Visa-branded Malaysian debit card routed domestically through MyDebit. The POS records the card brand; the acquirer records the route. Both are correct about different things. **Not a defect.**

The Touch 'n Go / DuitNow QR misclassification **is** real (mirror-image daily errors, plus their API claiming 5 Touch 'n Go payments on a day Touch 'n Go's own statement shows zero). The owner is testing that directly with the vendor and it is out of scope here.

---

## 3. What we are proposing to ask for

**Credential type**
- A **dedicated integration user**, separate from any POS/staff login, so revocation does not log out the tills. Their answer 5 already contemplates this.
- **Server-enforced read-only**, not read-only by agreement.
- Stated expiry, rotation procedure, and an out-of-hours revocation path.

**Endpoints — the four they confirmed**
`generate_z_report/v1` · `get_product_sales/v1` · `generate_hourly_report/v1` · `generate_refund_credit_note_report/v1`

**Endpoints we are additionally requesting**
`get_all_sales/v1` (bill list) · `view_order` (single receipt) · `get_product_modifier_sales/v1` · product/menu master · payment-method list · terminal list · table/floor list

**Staff attendance** — asked as a yes/no capability question, not assumed. The four report endpoints are sales-only. If it does not exist, hours stay manual.

**Coverage** — must work with `all_terminals: 1` across 2152, 2194, 2195 **and terminals added later**; historical access back to 14 August 2026.

**Closing principle given to their developer**
> *"If in doubt: include anything that only reads, exclude anything that can create, change, void, refund or delete."*

---

## 4. What I want you to attack

**4.1 Is "wide read-only" the right posture?**
The argument for: their developer will hit cases we did not enumerate, and a second request cycle costs weeks. The argument against: it invites a credential broader than the use case, and *"include anything that reads"* is exactly the kind of instruction that gets over-applied.

**I lean toward the wide version because the cost of a return trip is high. Tell me if that is wrong.**

**4.2 The PII problem I think we may be creating.**
`view_order` and bill-level detail plausibly carry **customer names, phone numbers and card last-4** — the saved sample response contained `last_4_card_digits`. A wide read credential therefore pulls personal data into Ishtaa's own storage, engaging Malaysian PDPA obligations that a Z-report summary does not.

**Should we scope bill-level detail out of the initial request, or ask whether customer identifiers can be suppressed at source?** This is the item I am least settled on, and it is the one most likely to be regretted rather than merely inconvenient.

**4.3 Have we mis-specified the endpoint list?**
Three of the names are inferred from the Postman collection rather than confirmed by the vendor. Wrong names may produce a wrong configuration. Is it better to describe capabilities and let them map to routes?

**4.4 Credential lifecycle — what is missing?**
We ask for expiry, rotation and revocation. Not asked: IP allow-listing, per-credential audit logging, or notification if the credential is used from an unexpected source. Worth adding, or scope creep against a vendor who has to build this by hand?

**4.5 Is anything being conceded by not asking now?**
Deliberately excluded: any write capability, and the data-ownership/export/retention terms. The latter has now been deferred twice. **Should it ride along with this request, or does bundling a legal ask into a technical one slow the technical one down?**

---

## 5. Constraints worth respecting in your answer

- The vendor is **cooperating and honest**, and has volunteered several faults against their own interest. Recommendations that treat them adversarially will not be followed and should not be.
- This is **one outlet**. Proposals sized for an enterprise integration are not proportionate.
- **Nothing has been built and no endpoint has been called.** That still holds.

Reply with what to change in the message before it is sent, not a general architecture review.
