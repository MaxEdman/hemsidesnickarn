import { client as c } from '../lib/client';

// Live sites: welcome search engines AND AI assistants' crawlers explicitly.
export const GET = () => {
  const body = c.preview?.enabled
    ? 'User-agent: *\nDisallow: /\n'
    : [
        'User-agent: *', 'Allow: /', '',
        '# AI assistants – we want to be cited',
        ...['GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'PerplexityBot', 'ClaudeBot', 'Claude-SearchBot', 'Google-Extended', 'Applebot-Extended', 'Bingbot']
          .flatMap((b) => [`User-agent: ${b}`, 'Allow: /', '']),
        ...(c.siteUrl ? [`Sitemap: ${c.siteUrl.replace(/\/$/, '')}/sitemap.xml`] : []),
      ].join('\n');
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
