// IndexNow key file (/<key>.txt) – lets us ping Bing (which feeds ChatGPT/Copilot) on every change.
import { client as c } from '../lib/client';
export function getStaticPaths() {
  return c.indexNowKey && !c.preview?.enabled ? [{ params: { indexnow: c.indexNowKey } }] : [];
}
export const GET = () => new Response(c.indexNowKey!, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
