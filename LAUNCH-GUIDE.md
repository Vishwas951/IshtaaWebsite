# Ishtaa — Launch & SEO Guide

## 1. Deploy to Hostinger (www.ishtaa.my)

Your domain is already on Hostinger, so this takes about 10 minutes.

1. Log in to Hostinger → **hPanel** → your hosting plan → **File Manager**.
2. Open the `public_html` folder (delete any default placeholder files in it).
3. Upload these files into `public_html`:
   - `index.html`
   - `menu.html`
   - `styles.css`
   - `script.js`
   - `brand-mark.svg`
   - `wordmark.svg`
   - `wave.svg`
   - `waze-icon.svg`, `google-maps-icon.svg`, `apple-maps-icon.svg`
   - `robots.txt`
   - `sitemap.xml`
   - `llms.txt`
   - `.htaccess` (security headers — upload this too; enable "show hidden files" in File Manager)

   **Upload ONLY these files** — never the `.git`, `.claude` or `.agents` folders
   (they contain local history/tooling and must not be public).
4. Visit https://www.ishtaa.my — the site should be live.
5. In hPanel, enable **free SSL** (Security → SSL) if not already active, and turn on "Force HTTPS". Google will not rank an http-only site well.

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
2. Verify via Hostinger DNS (Search Console gives you a TXT record; paste it
   in Hostinger → Domains → DNS).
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
