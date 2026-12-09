# Site template (hantverkare)

One Astro template, one JSON file per client in `clients/`.

```bash
cd site
CLIENT=zorans-maleri npm run dev      # live preview at http://localhost:4321
CLIENT=zorans-maleri npm run build    # static site -> dist/zorans-maleri/
```

## New client
1. Copy `clients/zorans-maleri.json` to `clients/<slug>.json` and fill it in.
2. Facts that come from Google (name, phone, address) are fine. Everything assumed
   for the preview goes in `assumed` so it gets confirmed with the owner before launch.
3. Don't copy Google photos or review texts into the site. Link to the Google listing instead.

## Preview vs. live
- `preview.enabled: true` shows the "Konceptförslag" banner, sets `noindex`, and disables the form.
- Going live means: `preview.enabled: false`, `form.provider: "web3forms"` + `accessKey`
  (the owner's own Web3Forms key, delivered to their email), fill in orgNr/email, and clear `assumed`.

Themes: navy, forest, slate, terracotta, charcoal.

## SEO & AI visibility (what the template does – Dec 2026 research, 2 rounds)
- **Reviews are the #1 AI signal** (9,600-answer study, Nov 2026: <10 reviews → named 2 %, 100–249 → 39 %).
  Every site has `/omdome/` – a short link to Google's review form for the owner to text customers.
- **Cost content:** `details.priceFactors` → "Vad påverkar priset?" + a "Vad kostar …?" FAQ (AI cites price/answer
  pages for cost questions). `priceFrom` only when the owner confirms a price.
- **Reference jobs:** `projects` (owner's own photos in `public/media/<slug>/`) on home + matching service page.
- **Registers:** certifications as `{name, url}` linking the public register entry (Elsäkerhetsverket, Säker Vatten, BKR).
- Schema is hygiene, not a lever (+3–5 points at equal reviews; Google: no special markup needed).
- **One page per service** (`/tjanster/<slug>/`) for every service with `details`. Business sites
  are the most-cited source in AI local answers; service+city pages are what gets quoted.
- **Answer-first:** H1 = trade + city; a "Kort om <företag>" summary + fact list right under the hero
  (AI citations come mostly from the top third of a page). Copy uses the company name, not "vi".
- **One connected JSON-LD @graph** on every page (also previews): business subtype + WebSite +
  WebPage(dateModified) + Service + BreadcrumbList + FAQPage, logo/image. No self-serving
  aggregateRating (against Google's rules) – we link to Google reviews instead.
- **Freshness:** `updated` drives the visible "Senast uppdaterad", dateModified and sitemap lastmod.
  Bump it when content really changes.
- **Reviews:** "Lämna ett omdöme"-link in the footer, derived from the place_id in `googleMapsUrl`.
- Generated `og.png` (share image) + `logo.png`; CSS inlined; ~30 KB pages, LCP ≈0.3 s on throttled 4G.
- robots.txt allows search + AI bots; sitemap.xml; llms.txt (cheap, but rarely read – don't sell it).

## Go-live SEO checklist (per customer)
0. `CLIENT=<slug> npm run check` must pass – it blocks unconfirmed `assumed` items and service texts shared with
   another client (Google: many near-identical templated pages = scaled content abuse). Rewrite the service pages
   with the owner: how THEY do the job, real reference jobs + photos.
1. `siteUrl`, `updated`, `preview.enabled: false`, real `email`/`orgNr`, clear `assumed`; owner has
   confirmed the service-page texts. Add `founded`, `certifications`, `geo`, `openingHours`, `sameAs`
   (Facebook, hitta.se, eniro, Reco, allabolag) when known.
2. `indexNowKey` (`openssl rand -hex 16`) → deploy → `CLIENT=<slug> node scripts/indexnow.mjs`.
3. Google Search Console (Domain property, DNS TXT) + submit sitemap; check the site is included in generative AI
   features and watch the Generative AI performance report. Bing Webmaster Tools (import from GSC).
4. Google Business Profile – CLAIMED, with the website link (26 % vs 4 % AI mentions): primary category, services, service area, website link, 10+ photos.
   Then Bing Places (import from Google) and Apple Business Connect.
5. Same NAP (name/address/phone) everywhere: hitta.se, eniro.se, allabolag.se, Reco.se.
6. Give the owner `<domain>/omdome/` – text it after every job; aim for 1–2 new reviews/month, answer all.
   Register entries (Elsäkerhetsverket/Säker Vatten/BKR) + branschorganisation membership as `certifications` urls.
7. Validate: https://validator.schema.org and Rich Results Test on the live URL.
