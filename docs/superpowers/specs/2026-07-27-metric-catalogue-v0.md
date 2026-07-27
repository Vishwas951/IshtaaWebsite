# Ishtaa Metric Catalogue — v0 (provisional)

**Status:** Provisional. **Nothing here is final until confirmed against Ishtaa-specific response payloads.**
**Date:** 2026-07-27
**Companion to:** `2026-07-21-ishtaa-owner-analytics-portal-design.md` (v6)

Every metric below is `indicated` or `unknown` in capability-matrix terms (design doc §5.2) — none is `confirmed`. A metric only enters the live catalogue once its inputs are demonstrated in a real Ishtaa response.

Each metric carries: a versioned definition, its treatment of voids/refunds/tax/service charge, freshness, and reconciliation state.

---

## 1. Trust & health (shown with every result, never optional)

| Metric | Definition |
|---|---|
| **Data freshness** | Time since last successful ingest, as `as of <timestamp MYT>` |
| **Reconciliation status** | `matches Warely` / `discrepancy` / `unverified` — a *current* fact, re-evaluated on every re-pull and able to regress |
| **Source completeness** | Whether the period's expected pulls all succeeded (no gaps, no partial pages) |

## 2. Core sales

| Metric | Notes |
|---|---|
| Gross item sales | Before discounts; excludes voids |
| Discount amount | **Excluding comps/staff meals — see §6** |
| Discount rate | Discount ÷ gross item sales |
| Void amount | Excluded from gross, reported separately |
| Refunds processed | By **processed date** |
| Restated refunds | Applied back to the **original sale date** |
| Net item sales | Excludes SST and service charge |
| SST collected | Reported separately |
| Service charge collected | Reported separately |
| **Cash rounding adjustment** | **Malaysia-specific — see §6. Must be modelled or cash reconciliation cannot balance** |
| Customer total | What the guest actually paid, inclusive of SST + service charge + rounding |
| Payment total | Sum of tenders; must equal customer total |
| Completed order count | Finalized/closed orders only |
| Average order value | Customer total ÷ completed orders |
| Items sold | Unit count |
| Average items per order | |
| **Covers (guest count)** | *If Warely captures it.* For dine-in, **spend per cover** is more meaningful than AOV |

## 3. Mix & performance

Sales by **channel** (dine-in / takeaway / delivery / kiosk) · by **payment method** (cash / card / TnG once live) · by **daypart** · by **terminal** · **product units sold** · **product net sales** · **modifier performance** *(only if modifier data is confirmed in responses)* · **top-product concentration** (share of sales from top *N* items).

## 4. Later phases

Contribution margin · margin % · popularity share · menu-engineering quadrant *(Phase 5, needs effective-dated costs)* · demand forecasts with intervals *(Phase 8, shadow-tested first)* · sales per labour hour *(needs attendance data)* · settlement variance *(Level 3 trust, much later)*.

## 5. Semantic defaults

1. **Only finalized/closed orders count.** *Open question:* an order still open at the business-day cutoff — excluded until closed, or attributed to the day it opened? Must be decided at Phase 0; affects late-night trade.
2. **Voids** are excluded from gross sales and reported separately.
3. **Refunds** support both a *processed-date* and an *original-sale restated* view. Both are published; neither is silently substituted for the other.
4. **Net item sales exclude SST and service charge.** Customer total shows them separately.
5. **Money is integer sen** throughout.
6. **Comparisons use comparable trading days** — and comparability must account for **public holidays, school holidays and Ramadan**, which shift Malaysian restaurant demand materially. A naive "same weekday last week" comparison across Ramadan is misleading.
7. **Every result carries freshness and reconciliation state.**

## 6. Additions beyond the reviewer's list, with reasons

- **Cash rounding adjustment.** Malaysia rounds cash payments to the nearest 5 sen. Card and e-wallet payments are not rounded. If this is not modelled as its own line, cash reconciliation will be permanently off by small amounts and the discrepancies will look like a bug forever. Needs confirmation of how Warely represents it.
- **Comps and staff meals separated from customer discounts.** If staff meals are rung as discounts, the discount rate becomes meaningless as a commercial signal. These are a cost of employment, not a pricing decision, and belong in their own line.
- **Covers / guest count.** Restaurants think in covers. If Warely captures it, spend-per-cover and covers-per-daypart are more actionable than order counts — and they are the input to any future labour-scheduling work.
- **Sales by terminal** was implied but should be explicit, since it is also the guard against double counting across `all_terminals` / `is_combined_report` report variants.

## 7. Open questions blocking finalisation

1. Does the sales response include line items and modifiers, or only headers?
2. How are comps/staff meals represented — a discount type, a payment type, or something else?
3. How is cash rounding represented?
4. Does Warely expose guest count / covers?
5. Are SST and service charge returned per line, per order, or only as totals?
6. How are split payments represented?
7. What exactly does a Z-report include, and does it restate after later refunds? (Design doc §8 contradiction.)
8. Business-day cutoff, and the treatment of orders open across it.
