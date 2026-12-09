// Pre-launch check for a LIVE client site:   CLIENT=<slug> npm run check
// Fails if the site would go live with unconfirmed assumptions or with service texts that also
// appear on another client's site. Google's AI guide (May 2026) warns that many near-identical
// templated pages can count as "scaled content abuse" – live pages must be the owner's own.
import { readFileSync, readdirSync } from 'node:fs';
const slug = process.env.CLIENT;
const load = (f) => JSON.parse(readFileSync(`clients/${f}`, 'utf8'));
const c = load(`${slug}.json`);
const problems = [];
if (c.preview?.enabled) problems.push('preview.enabled is still true');
if (!c.siteUrl) problems.push('siteUrl missing');
if (c.assumed?.length) problems.push(`${c.assumed.length} unconfirmed assumptions:\n    - ${c.assumed.join('\n    - ')}`);
if (c.form?.provider !== 'web3forms' || !c.form.accessKey) problems.push('form not live (web3forms accessKey)');
if (!c.updated) problems.push('updated (YYYY-MM-DD) missing');
if (!c.googleMapsUrl) problems.push('googleMapsUrl missing (Business Profile must be claimed and link to the site)');

const sentences = (o) => JSON.stringify(o.services.map((s) => s.details ?? {})).split(/(?<=[.!?])\s+|","/).map((x) => x.trim()).filter((x) => x.length > 60);
const mine = new Set(sentences(c));
for (const f of readdirSync('clients').filter((f) => f.endsWith('.json') && f !== `${slug}.json`)) {
  const other = load(f);
  const shared = sentences(other).filter((x) => mine.has(x.replaceAll(other.name, c.name)) || mine.has(x));
  if (shared.length) problems.push(`${shared.length} service-text sentence(s) also used by ${other.slug} – rewrite with the owner's own details`);
}
if (problems.length) { console.error(`✗ ${slug} is NOT ready to go live:\n  - ${problems.join('\n  - ')}`); process.exit(1); }
console.log(`✓ ${slug} ready to go live`);
