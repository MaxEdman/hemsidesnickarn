// 1200×630 share image (Facebook/Messenger/SMS previews + schema `image`). Generated at build.
import sharp from 'sharp';
import { client as c } from '../lib/client';
import { brandColor, accentColor, initials, esc } from '../lib/brand';

export async function GET() {
  const name = c.name.length > 26 ? c.name.slice(0, 25) + '…' : c.name;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630">
  <rect width="1200" height="630" fill="${brandColor}"/>
  <rect x="0" y="600" width="1200" height="30" fill="${accentColor}"/>
  <rect x="80" y="80" width="120" height="120" rx="24" fill="${accentColor}"/>
  <text x="140" y="160" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="56" fill="${brandColor}" text-anchor="middle">${esc(initials)}</text>
  <text x="80" y="330" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="76" fill="#ffffff">${esc(name)}</text>
  <text x="80" y="410" font-family="Helvetica, Arial, sans-serif" font-size="42" fill="#ffffff" fill-opacity=".85">${esc(`${c.trade} i ${c.serviceArea.slice(0, 2).join(' & ')}`)}</text>
  <text x="80" y="520" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="44" fill="${accentColor}">${esc(c.phone)}${c.rot ? '  ·  ROT-avdrag' : ''}</text>
</svg>`;
  const png = await sharp(Buffer.from(svg)).png({ compressionLevel: 9 }).toBuffer();
  return new Response(png, { headers: { 'Content-Type': 'image/png' } });
}
