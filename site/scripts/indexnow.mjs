// Ping IndexNow (Bing, Yandex, Seznam, Naver…) with every URL in a LIVE client's sitemap.
//   CLIENT=<slug> node scripts/indexnow.mjs      (after deploying the live site)
import { readFileSync } from 'node:fs';
const c = JSON.parse(readFileSync(`clients/${process.env.CLIENT}.json`, 'utf8'));
if (!c.siteUrl || !c.indexNowKey || c.preview?.enabled) throw new Error('Needs siteUrl + indexNowKey and preview disabled');
const base = c.siteUrl.replace(/\/$/, '');
const xml = await (await fetch(`${base}/sitemap.xml`)).text();
const urlList = [...xml.matchAll(/<loc>(.*?)<\/loc>/g)].map((m) => m[1]);
const res = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST', headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host: new URL(base).host, key: c.indexNowKey, keyLocation: `${base}/${c.indexNowKey}.txt`, urlList }),
});
console.log(`IndexNow: ${res.status} for ${urlList.length} URLs`);
