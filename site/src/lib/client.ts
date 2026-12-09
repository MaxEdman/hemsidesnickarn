import type { Service } from './types';
import type { Client } from './types';

// Pick the client by the CLIENT env var at build time: CLIENT=zorans-maleri npm run build
const files = import.meta.glob<{ default: Client }>('../../clients/*.json', { eager: true });

function load(): Client {
  const slug = process.env.CLIENT;
  const available = Object.keys(files).map((f) => f.split('/').pop()!.replace('.json', ''));
  if (!slug) throw new Error(`Set CLIENT=<slug>. Available: ${available.join(', ')}`);
  const mod = files[`../../clients/${slug}.json`];
  if (!mod) throw new Error(`No client "${slug}". Available: ${available.join(', ')}`);
  const c = mod.default;
  for (const k of ['name', 'phone', 'trade', 'tagline', 'services'] as const) {
    if (!c[k] || (Array.isArray(c[k]) && !(c[k] as unknown[]).length)) throw new Error(`${slug}: missing "${k}"`);
  }
  return c;
}

export const client = load();
export const telHref = (phone: string) => 'tel:' + phone.replace(/[^\d+]/g, '').replace(/^0/, '+46');

// Base-aware internal links: previews live under /<slug>/, live sites at /.
export const url = (path = '') => {
  const base = import.meta.env.BASE_URL.endsWith('/') ? import.meta.env.BASE_URL : import.meta.env.BASE_URL + '/';
  return base + path;
};

// ---- Helpers shared by pages, schema and endpoints ----

export const slugify = (s: string) =>
  s.toLowerCase().replace(/[åä]/g, 'a').replace(/ö/g, 'o').replace(/é/g, 'e')
    .replace(/&/g, 'och').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export const serviceSlug = (s: Service) => s.slug ?? slugify(s.title);
/** Services that have enough content for their own page. */
export const servicePages = () => client.services.filter((s) => s.details);
export const servicePath = (s: Service) => `tjanster/${serviceSlug(s)}/`;

/** Absolute origin for schema/OG URLs: the live domain, or the preview URL. */
export const origin = (client.siteUrl ?? `https://forslag.hemsidesnickarn.se/${client.slug}`).replace(/\/$/, '');
export const absUrl = (path = '') => `${origin}/${path.replace(/^\//, '')}`;

/** Date of the last real content change (YYYY-MM-DD). */
export const updated = client.updated ?? new Date().toISOString().slice(0, 10);
export const updatedText = new Date(updated + 'T12:00:00').toLocaleDateString('sv-SE', { day: 'numeric', month: 'long', year: 'numeric' });

/** Google "write a review" link – derived from the Maps place_id when not given. */
export const reviewLink = (() => {
  if (client.reviewUrl) return client.reviewUrl;
  const id = client.googleMapsUrl?.match(/place_id:([\w-]+)/)?.[1];
  return id ? `https://search.google.com/local/writereview?placeid=${id}` : undefined;
})();

/** Certifications normalised to {name, url?}. */
export const creds = (client.certifications ?? []).map((x) => (typeof x === 'string' ? { name: x } : x));
