import { client as c } from '../lib/client';
import { llmsTxt } from '../lib/seo';

export const GET = () => new Response(llmsTxt(c), { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
