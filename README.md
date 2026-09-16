# Ishtaa — South Indian Fusion Kitchen

Website for Ishtaa, Bandar Mahkota Cheras, Selangor, Malaysia — https://www.ishtaa.my

Static site: plain HTML, CSS and vanilla JavaScript, deployed to Cloudflare Workers.

**There is a build step.** `index.html` and `menu.html` are the source of truth; `styles.min.css` and the `zh/`, `ja/` and `ko/` directories are generated. Run `python3 build-i18n.py` after any content change — it also fails the build if a price disagrees with itself anywhere on the site. Never hand-edit the generated files. See `LAUNCH-GUIDE.md` for the full build, cache-version and deploy steps.

| File | Purpose |
|---|---|
| `index.html` | Homepage: story, favourites, location, FAQ |
| `menu.html` | Full menu with live search, veg/non-veg filter and bill estimator |
| `styles.css` | Design system (brand navy `#212c62`, gold, liquid glass) |
| `script.js` | Estimator, filters, search suggestions, a11y helpers |
| `brand-mark.svg` / `wordmark.svg` | Official logo assets |
| `_headers` | Security headers (Cloudflare Workers static assets) |
| `.assetsignore` | Default-deny publication rules; explicitly approved assets only |
| `LAUNCH-GUIDE.md` | Deployment + SEO launch checklist |

© Ishtaa Sdn. Bhd. All rights reserved. Not open source.
