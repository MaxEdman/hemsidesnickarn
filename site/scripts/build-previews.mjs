// Builds every client with preview.enabled into one static folder for the shared
// preview site (forslag.hemsidesnickarn.se/<slug>/), plus root files.
//
//   npm run build:previews            -> dist-previews/
//   npm run deploy:previews           -> build + upload to Cloudflare Pages
import { execSync } from 'node:child_process';
import { readdirSync, readFileSync, writeFileSync, rmSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const OUT = 'dist-previews';
const MAIN_SITE = 'https://hemsidesnickarn.se';

rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });

const clients = readdirSync('clients')
  .filter((f) => f.endsWith('.json'))
  .map((f) => JSON.parse(readFileSync(join('clients', f), 'utf8')))
  .filter((c) => c.preview?.enabled);

for (const c of clients) {
  console.log(`\n=== ${c.slug} ===`);
  execSync('npx astro build', {
    stdio: ['ignore', 'ignore', 'inherit'],
    env: { ...process.env, CLIENT: c.slug, BASE: `/${c.slug}/`, OUT: `./${OUT}/${c.slug}` },
  });
  if (c.assumed?.length) console.log(`  ⚠ ${c.assumed.length} unconfirmed assumptions (fine for preview)`);
}

// Root: no listing of prospects – just send visitors to the main site.
writeFileSync(join(OUT, 'index.html'),
  `<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">` +
  `<meta http-equiv="refresh" content="0;url=${MAIN_SITE}"><title>Hemsidesnickarn</title>` +
  `<a href="${MAIN_SITE}">Hemsidesnickarn</a>`);

writeFileSync(join(OUT, '404.html'),
  `<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">` +
  `<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sidan finns inte</title>` +
  `<body style="font-family:system-ui;max-width:560px;margin:15vh auto;padding:0 20px;color:#1b1f24">` +
  `<h1>Förslaget finns inte längre</h1><p>Det här konceptförslaget har tagits bort.</p>` +
  `<p><a href="${MAIN_SITE}">Till Hemsidesnickarn</a></p></body>`);

writeFileSync(join(OUT, 'robots.txt'), 'User-agent: *\nDisallow: /\n');

// Cloudflare Pages headers: never index previews; basic hardening.
writeFileSync(join(OUT, '_headers'), `/*
  X-Robots-Tag: noindex, nofollow
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
`);

console.log(`\nBuilt ${clients.length} preview(s) into ${OUT}/: ${clients.map((c) => c.slug).join(', ')}`);
