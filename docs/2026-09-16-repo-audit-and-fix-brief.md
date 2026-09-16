# Brief: audit and fix the Ishtaa website repo

**Date:** 16 September 2026
**For:** Codex / ChatGPT
**Mode:** Unlike the 7 September audit, which proposed changes for approval, **you are doing the fixing this time.**
**Baseline:** `main` @ `70c6d7c` (local and `origin/main` are level).

The site is **live and trading**. A broken deploy costs a real restaurant real covers, so the verification protocol in §9 is not optional.

---

## 1. What this repo is

A static marketing site for a South Indian restaurant in Cheras, Selangor. Plain HTML, CSS and vanilla JavaScript. **No framework, no bundler, no package.json, no node_modules, no test suite.** 88 tracked files, ~4,300 lines across the five files that matter.

| File | Role |
|---|---|
| `index.html`, `menu.html` | **Sources of truth.** English. Everything else derives from these |
| `styles.css` | Source. `styles.min.css` is generated |
| `script.js` | All behaviour. Shared by both pages |
| `build-i18n.py` | The build. Generates zh/ja/ko, minifies CSS, stamps dates, writes docs exports, and **gates on price consistency** |
| `_headers` | Cloudflare edge security headers |
| `wrangler.jsonc` | Deploy config |

Two user-facing features: a **menu with filters and search**, and a **bill estimator**.

---

## 2. The three rules that break things if ignored

**2.1 Never hand-edit generated files.** `zh/`, `ja/`, `ko/`, `styles.min.css`, `docs/ishtaa-menu-list.md` and `docs/ishtaa-menu-4lang.csv` are **all build output**. Edit the English source, then run `python3 build-i18n.py`. A fix typed directly into `zh/menu.html` disappears on the next build and will look like a haunting.

**2.2 The deployment allowlist is actually a denylist.** `wrangler.jsonc` sets `assets.directory` to the **repository root**, and `.assetsignore` lists what to exclude. **Any new file you add is publicly served by default.** This already caused a leak: compiled Python bytecode was live at `https://www.ishtaa.my/__pycache__/…pyc` until 7 September. If you add any file, decide whether it belongs in `.assetsignore`.

**2.3 Cache versions are manual and must be exact.** `styles.min.css?v=YYYYMMDD` and `script.js?v=YYYYMMDD` appear in `index.html` and `menu.html` only; the build copies them to the three translated versions.

- Changed `styles.css` or `script.js`? **Bump both occurrences** or returning visitors keep the stale file.
- Didn't change them? **Do not bump.** I bumped one and not the other once, which split the cache so a visitor downloaded the same stylesheet twice.

---

## 3. Do NOT delete these, even though they look unused

This is the category most likely to cause damage. Every item here would be flagged by a naive "find orphaned files" pass.

| Item | Why it looks dead | Why it must stay |
|---|---|---|
| `robots.txt`, `llms.txt` | **Zero references from any HTML** | Fetched directly by crawlers and AI agents. `llms.txt` was just rewritten and is current |
| `_headers` | Zero references; returns **404** on the live site | Cloudflare *consumes* it to set CSP/HSTS. A 404 is the correct, expected response |
| `sitemap.xml` | Referenced only from `robots.txt` | Search engines fetch it directly |
| `og-image.png` | Only in `<meta>` tags | Social and chat link previews |
| `.dish-photo--pending` (CSS) | Was genuinely unused for weeks and carries a comment saying so | **Deliberately kept for the next photo-less dish. It is in use again today** for the two Ala Carte Rice items |
| `wordmark.svg` | Referenced only from `styles.css` | Footer brand lockup |
| `notes-translation-review-zh.md`, `-ja.md` | Look like scratch notes | Review records. **Korean review is still outstanding** |
| `docs/` | Not deployed (`.assetsignore` line 23) | Tracked design history and vendor handoffs. Still referenced |
| `TAX_CONFIG` in `script.js` | Hardcoded rates | Awaiting the accountant. See §6 |

**Untracked files in `docs/` — `Ishtaa_August_2026_Shareholder_Report.pdf` and `Ishtaa_September_2026_MTD_Shareholder_Report.pdf`. These are the owner's financial documents. Do not commit them, do not move them, do not open them.** Never run `git add -A` in this repo.

---

## 4. Code that looks redundant but is load-bearing

I broke two of these myself by "cleaning them up". Please don't repeat it.

**`footer .foot-col .brand-lockup { display: inline-flex }`** — looks like a verbatim duplicate of a rule above it. It exists to out-specify `.foot-col a { display: block }` (0,1,1 beats 0,1,0). I deleted it once and the footer logo collapsed.

**`.fav-card[hidden] { display: none }`** — looks like it restates the browser default. It doesn't: `.fav-card { display: flex }` overrides the user-agent `[hidden]` rule, so without this, *every* homepage favourite renders instead of the three for the current daypart.

**`.dish > *, .fav-card > * { position: relative; z-index: 1 }`** (`styles.css` 192–193, inside the `hover: hover` media query, so it does not apply on touch) — fixes a dark smudge the hover glow left near the ADD button. Consequence: **`.rec-flower` and `.soon-badge` must stay defined *after* it** (they sit at 1376 and 1403), or on equal specificity they lose `position: absolute` to it. Note the selector wraps across two lines, so a single-line grep will not find it.

**The `.reveal` / `js-reveal` dance** (inline `<head>` script + `try/catch` + an IntersectionObserver probe with a 1.2s timeout) looks over-engineered. Each branch covers a real failure: JS disabled, `script.js` missing or throwing, and — observed in a real browser — an IntersectionObserver that *constructs successfully and never fires*. Simplifying this reintroduces a blank homepage.

**`.tray { max-height: calc(100dvh - 108px) }`** — the 108px clears the fixed nav, which sits at `z-index: 100` above the tray's 92. Without it the estimator's header and close button scroll off the top of a phone.

---

## 5. Deliberate behaviour that will read as a bug

- **The estimator is not a shopping cart.** No ordering, no payment, no submission. It totals a bill so diners can budget. Do not "complete" it into checkout.
- **`.dish--soon` cards have their stepper removed on purpose.** Ten dishes (Polichattu Fish, Fish Head Curry, the whole Nasi Lemak section) are marked "Available soon". Letting someone add an unorderable dish to their estimate is the bug; removing the control is the fix.
- **`data-price="12.9"` vs the visible `RM 12.90`** is intentional. `check_prices()` compares them as floats and separately enforces two-decimal display.
- **Prices exist in four places** — visible card, `data-price`, JSON-LD offer, and the homepage favourite. That duplication is guarded, not accidental (§9).
- **`check_prices()` is a release gate, not dead code.** It raises `SystemExit` and stops the build. Do not soften it.
- **Chinese uses `zh-CN`** as the `<html lang>` and dictionary key. Not a typo.

---

## 6. Known and accepted — do not re-report, do not silently change

The 7 September audit surfaced these. They were triaged and deliberately deferred. **If you want to change any of them, propose it; don't just do it.**

- **Menu search is not a full ARIA combobox.** It supports typing and Arrow/Enter but lacks `aria-activedescendant` and listbox semantics. A full rebuild was judged not worth it yet. (The focus-loss bug in that area *was* fixed.)
- **Dietary indicator `aria-label`s are hardcoded English** on translated pages. Queued for the next translation pass.
- **The shader reads canvas dimensions every frame** despite a ResizeObserver existing. No slow-device measurement was ever taken. Do not optimise without one.
- **Recommendations use the visitor's device clock**, not restaurant-local time. Open question, not yet decided.
- **`TAX_CONFIG` is 10% service charge and 6% SST.** The POS currently charges neither. This is an unresolved business question with the accountant, not a code defect.

---

## 7. Owner-controlled — propose, never edit

**Menu content is the owner's.** Dish names, descriptions, prices, which items are Chef Recommended, and which are "Available soon" are business decisions. If you spot an inconsistency (a price that disagrees with the POS, a description that reads oddly), **report it**. Do not edit it.

Same for: opening hours, address, phone number, social links, and the "Available soon" list.

**Do not machine-translate.** Chinese and Japanese were human-reviewed; **Korean has not been**. Adding fresh machine translations silently degrades reviewed work. New strings need dictionary entries — flag them, and say they need review.

**Prose has a house style:** no em-dashes in body copy. The owner asked for them removed because they read as AI-written. Don't reintroduce them.

---

## 8. Hard boundaries

**Never:**
- Commit, move or open the shareholder PDFs. Never `git add -A`.
- Delete, merge or force-push the `cloudflare/workers-autoconfig` branch, or drop `stash@{0}`. Both are flagged as probably stale; **the owner has explicitly not decided yet.**
- Rewrite history, force-push, or amend anything already on `origin`.
- Deploy (`wrangler deploy`), or run a dev server outside the documented flow.
- Call the Warely POS API or any external API. No credentials exist in this repo and none may be added. `docs/` contains vendor correspondence that was deliberately scrubbed of tokens — keep it that way.
- Loosen the CSP in `_headers`. If a change needs a new origin, say so and justify it; don't widen it quietly.
- Add a dependency, framework, bundler or `package.json`.
- Touch anything under `~/Documents/ishtaa` — outside this repo, contains financial and personal records.

**Accessibility target is WCAG 2.2 AA.** Don't regress it.

**Mobile matters disproportionately.** The owner reviews on an iPhone 17 Pro Max and most diners arrive on phones. Test at 390×844 as well as desktop.

---

## 9. How to verify every change

There is no test suite. **The build is the test.**

```
python3 build-i18n.py
```

It must print `prices consistent: 44 dishes, 51 schema offers, 6 homepage cards`, write six translated pages each `schema valid`, and regenerate the docs exports. Any failure stops the build.

**For any refactor that should not change output, prove it:**

```
md5 -q zh/index.html zh/menu.html ja/index.html ja/menu.html ko/index.html ko/menu.html
# make the change, rebuild, compare
```

Byte-identical output is the standard of proof. I used exactly this to remove 18 dead translation entries safely.

**Removing i18n dictionary entries has a specific hazard:** many lines carry **two entries**, so line-based deletion silently destroys a neighbouring live translation. It happened once. Delete entry-by-entry with a regex, then prove byte-identical output.

**After a JS or CSS change**, load both pages at 390×844 and 1280×820, confirm no console errors, and check the estimator still adds, expands, clears and resets its `aria-expanded`.

---

## 10. Where to focus

The 7 September audit's Tier 1 and Tier 2 are **done and verified in production**. Don't redo them. Genuinely useful now:

1. **Correctness bugs in `script.js`** — 712 lines, no tests. Filters combined with search combined with the daypart logic is the least-exercised area.
2. **`build-i18n.py`** — 1,062 lines, and I have now made three mistakes in it (a fallback that hoisted imports above the shebang, an unwired function, a missing import that passed `py_compile` and failed at runtime). It deserves a careful read from someone who didn't write it.
3. **Accessibility** against WCAG 2.2 AA, excluding the known combobox gap.
4. **Security**: CSP correctness, the deploy denylist, anything that could leak.
5. **Genuine dead code and stale content** — §3 first, and when in doubt, ask rather than delete.
6. **Consistency** between the four places a price lives, the homepage `FAV_SOURCES` / `REC_POOLS` / `data-rec` triangle, and section counts in the category nav.

---

## 11. What I want back

For each change: **what you changed, why, and the evidence it is safe** (build output, byte-identical proof where applicable, or a screenshot).

Keep commits focused and use the repo's existing style. End commit messages with:

```
Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
```

**List separately anything you chose *not* to change and why** — especially where §3 through §7 stopped you. That list is as useful as the fixes.

And please **flag anything in this brief that turns out to be wrong.** I wrote it from memory of this codebase; if a claim here doesn't match what you find, the brief is the thing at fault, not you.
