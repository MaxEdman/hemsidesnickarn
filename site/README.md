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
