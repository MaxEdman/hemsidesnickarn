import { client as c } from '../lib/client';

// Live sites: welcome search engines AND AI assistants (both their search crawlers and the
// user-triggered fetchers that run when someone asks about the business).
const AI_BOTS = [
  'Googlebot', 'Bingbot', 'Applebot', 'DuckDuckBot',
  'OAI-SearchBot', 'ChatGPT-User', 'GPTBot',                 // OpenAI
  'Claude-SearchBot', 'Claude-User', 'ClaudeBot',            // Anthropic
  'PerplexityBot', 'Perplexity-User',                        // Perplexity
  'Google-Extended', 'Applebot-Extended',                    // Gemini / Apple Intelligence
  'DuckAssistBot', 'MistralAI-User', 'Meta-ExternalAgent', 'Amazonbot',
];

export const GET = () => {
  const body = c.preview?.enabled
    ? 'User-agent: *\nDisallow: /\n'
    : [
        'User-agent: *', 'Allow: /', '',
        '# Search engines and AI assistants – we want to be found and cited',
        ...AI_BOTS.flatMap((b) => [`User-agent: ${b}`, 'Allow: /', '']),
        ...(c.siteUrl ? [`Sitemap: ${c.siteUrl.replace(/\/$/, '')}/sitemap.xml`] : []),
      ].join('\n');
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
