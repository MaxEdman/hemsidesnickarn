import { absUrl, servicePages, servicePath, updated } from '../lib/client';

export const GET = () => {
  const paths = ['', ...servicePages().map(servicePath), 'integritetspolicy/'];
  const urls = paths.map((p) => `  <url><loc>${absUrl(p)}</loc><lastmod>${updated}</lastmod></url>`);
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('\n')}\n</urlset>\n`,
    { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
};
