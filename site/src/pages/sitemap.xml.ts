import { client as c } from '../lib/client';

export const GET = () => {
  const base = (c.siteUrl ?? '').replace(/\/$/, '');
  const today = new Date().toISOString().slice(0, 10);
  const urls = ['/', '/integritetspolicy/'].map((p) => `  <url><loc>${base}${p}</loc><lastmod>${today}</lastmod></url>`);
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('\n')}\n</urlset>\n`,
    { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
};
