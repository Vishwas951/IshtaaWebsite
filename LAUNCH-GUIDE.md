# Ishtaa — Launch & SEO Guide

## 1. Build and deploy (www.ishtaa.my)

The site is hosted on **Cloudflare Workers**, configured in `wrangler.jsonc`.
It is a static site, but it is **not** a no-build site — the English pages are
the source of truth and the other three languages are generated from them.

### Every time you change content

```
python3 build-i18n.py
```

That one command:
- runs `check_prices()` first, and **fails the build** if a price disagrees
  with itself between the visible card, the estimator, the structured data
  and the homepage recommendations
- regenerates `styles.min.css` from `styles.css`
- regenerates `zh/`, `ja/` and `ko/` from `index.html` and `menu.html`
- validates every JSON-LD block

All English and translated schema, exports and other outputs are prepared before
any file is replaced. Validation failures leave existing output untouched. Writes
are staged and replaced atomically **per file**, not as a whole-repository
transaction. If a build is interrupted during replacement, rerun it and require
a successful exit plus the checks below before committing or publishing.
The source-date check includes both staged and unstaged content edits.

**Never edit `styles.min.css` or anything under `zh/`, `ja/`, `ko/` by hand.**
They are build outputs and your changes will be overwritten.

### If you changed `styles.css` or `script.js`

Bump the cache version in **`index.html` and `menu.html` only** (the build
copies it to the other languages), then rebuild:

```
styles.min.css?v=YYYYMMDD
script.js?v=YYYYMMDD
```

Browsers cache both aggressively. Skip this and visitors keep the old file.
For a second change on the same day, add a revision suffix (e.g. `20260916-1`).
Only bump the assets that changed. The homepage's `reveal-init.js` is a separate
head script with the same cache-version requirement when its content changes.

### Deploy

```
npx wrangler deploy
```

`.assetsignore` now **blocks every file by default** and explicitly permits
only the site's pages, browser assets and crawler files.
New visitor-facing files, including photos, need an exact `!/<path>` entry.
Private documents, source files and tests must never be added to that list.
Keep `_headers` present in the repository root but **excluded from public
assets**. Wrangler reads it separately as edge configuration; do not add an
allowlist entry for it. After deployment, its URL must return 404 while page
responses must still carry the configured CSP and other security headers.

Before publishing, run the dependency-free release checks as well as the build:

```
python3 -B -m unittest discover -s tests -v
```

These checks use Git's ignore-pattern matcher to verify that required assets
are permitted and private/unexpected files remain excluded. They do not deploy.

Optional interaction checks are in `tests/browser-smoke.cjs`. Playwright is
installed **globally, outside this project**, so the repository stays free of
`package.json` and `node_modules`. One time per machine:

```
npm install -g playwright
playwright install chromium
```

Then from the repository root:

```
PLAYWRIGHT_MODULE="$(npm root -g)/playwright" node tests/browser-smoke.cjs
```

Expect `20 browser scenarios passed`. `CHROME_BIN` is only needed to point at
your own Chrome instead of Playwright's bundled Chromium. These tests serve local files through
browser request interception with the real CSP, stub third-party requests, and
exercise four languages at phone and desktop sizes plus reveal failure modes.
They do not test real Google services or replace an iPhone/Safari check.

### After deploying

- Load https://www.ishtaa.my and hard-refresh (Cmd+Shift+R)
- Check one translated page, e.g. https://www.ishtaa.my/zh/menu.html
- Confirm the estimator adds an item and totals correctly

## 2. Google Business Profile — this is what actually ranks you

Your website supports the ranking; your Business Profile IS the ranking for
"Indian restaurants near me". Do all of these:

1. **Complete every field**: business name (Ishtaa), category
   ("South Indian restaurant" as primary, "Indian restaurant" as secondary),
   address, service area, hours (add them the moment you know them).
2. **Add the website**: https://www.ishtaa.my — this links the Profile to the
   schema markup already in the site, which is what Google's AI reads.
3. **Verify the listing** (postcard/video verification). Unverified = invisible.
4. **Photos**: upload 10+ real photos as soon as renovation finishes.
   Listings with photos get dramatically more clicks.
5. **Reviews**: after opening, ask happy customers to review. Review count +
   recency is the single biggest "near me" ranking factor.
6. Mark the profile "Opening date: [date]" — Google supports pre-opening
   listings and even shows an "Opening soon" label.

## 3. Google Search Console (10 minutes, do once)

1. Go to https://search.google.com/search-console → add property `ishtaa.my`.
2. Verify via DNS. Search Console gives you a TXT record; add it in
   **Cloudflare → your domain → DNS** (the domain's nameservers are
   `alfred.ns.cloudflare.com` / `mallory.ns.cloudflare.com`).
3. Submit the sitemap: `https://www.ishtaa.my/sitemap.xml`.
4. Request indexing for both pages.

## 4. What's already built into the site for SEO / AI search

- **Restaurant schema (JSON-LD)** with full address — this is what Google AI
  Overviews, Perplexity, and ChatGPT read to answer "Indian restaurants in
  Cheras". It's in `index.html` `<head>`.
- **FAQ schema** — eligible for rich results and heavily used by AI answers.
- Localised titles/descriptions targeting "South Indian restaurant Cheras",
  "Bandar Mahkota Cheras".
- Sitemap + robots.txt, canonical URLs, semantic HTML.

## 5. Still TODO (blocked on you)

| Item | Where to update |
|---|---|
| Confirm SST / service charge rates with accountant | `script.js` top — `TAX_CONFIG` (currently 10% service, 6% SST) |
| ~~Real logo file~~ | Done — official flower mark (`brand-mark.svg`) + script wordmark (`wordmark.svg`) integrated |
| ~~Exact map pin~~ | Done — Waze/Apple short links + Google coordinates (3.055611, 101.789444) wired into links, embed and schema |
| Phone / WhatsApp / socials | `index.html` + `menu.html` Contact blocks + add `"telephone"` to JSON-LD in `index.html` |
| Confirm hours (site says Tue–Sun 11–10, Mon closed) | `index.html` hours block + JSON-LD `openingHoursSpecification` |
| Real photos when renovation done | Add to dish cards + Business Profile + `"image"` in JSON-LD |
| Opening date | Hero badge + FAQ answers + Business Profile |
| Halal status (if applicable) | Worth stating explicitly on site + Profile — it's a top search filter in Malaysia |
| Book-a-table | Once you have WhatsApp, a wa.me link is the simplest reservation button |

## 6. Honest expectations

Ranking top for "Indian restaurants near me" in Cheras is achievable but not
instant: expect Google to index within days, but competitive local ranking
builds over 2–3 months and depends mostly on reviews and a complete Business
Profile. The site removes every technical obstacle; the rest is operational.
