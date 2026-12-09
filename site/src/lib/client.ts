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
