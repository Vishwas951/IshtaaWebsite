# Product

## Register

brand

## Users
Prospective diners in Cheras, Bandar Mahkota Cheras, Kajang, and southern Kuala Lumpur, discovering Ishtaa pre-opening through Google Search, Google Business Profile, or AI assistants (ChatGPT, Gemini, Perplexity, Claude, Google AI Mode). Increasingly also English/Mandarin/Japanese/Korean-speaking visitors via the language switcher. Job to be done: decide whether to visit, find hours/location/menu/prices, check dietary fit (veg/non-veg), and soon book a table.

## Product Purpose
Pre-launch and ongoing marketing site for Ishtaa, a South Indian fusion restaurant in Bandar Mahkota Cheras, Selangor. Builds awareness and trust ahead of opening, presents the full menu with prices and an unofficial bill estimator, and converts interest into future reservations and foot traffic. Success = strong local and AI-search visibility, accurate crawlable information (address, hours, menu), and enough polish to read as worth crossing town for.

## Brand Personality
Warm, refined, inviting. Navy-and-gold liquid-glass system with a script wordmark and hand-drawn wave motifs — a modern South Indian × Malaysian fusion identity that reads as considered and high-end without implying an expensive kitchen behind it.

## Anti-references
Should not read as a generic AI-generated template or free-website-builder default — the owner has explicitly said the site should not look like "even free websites can do." Avoid emoji-as-icons, boilerplate stock-photo hero clichés, and cookie-cutter card grids with no point of view.

## Design Principles
1. High-end look, accessible price point — every visual decision should read as considered and premium without implying expensive.
2. SEO and AI-search visibility are non-negotiable — no feature ships if it regresses Google indexing, JSON-LD schema accuracy, or answerability by AI assistants.
3. Zero regressions in responsiveness across breakpoints (mobile / tablet / desktop) when adding any feature.
4. Verify before claiming done — real browser checks over assumptions, especially for accessibility and interactive behavior.
5. English is the single source of truth for content; the zh/ja/ko pages are generated from it (`build-i18n.py`) and are drafts pending native-speaker review before they're trusted as launch-ready.
6. The current visual system deliberately uses liquid-glass cards, kicker labels above sections, and numbered menu section headings, arrived at through iterative review earlier in this project. Recorded here as context, not as a protected exception — `/impeccable critique`, `audit`, and `polish` may still evaluate them like any other choice.

## Accessibility & Inclusion
WCAG 2.2 AA. Already implemented and verified this session: measured 4.5:1+ text contrast, visible focus rings, skip-to-content link, semantic landmarks and heading hierarchy, 44px+ touch targets, aria-labels on icon-only and dynamic controls, reduced-motion support, keyboard-operable estimator and filters (menu search supports typing and Arrow/Enter, but is not yet a full ARIA combobox — see the September 2026 audit). Google Analytics 4 is loaded on every page via `ga.js` (measurement ID in that file), so the site **does** collect visitor analytics and set cookies. There are no forms and no first-party account or payment data. PDPA/GDPR position to be confirmed with the accountant; revisit again if WhatsApp booking or any form is added.
