// 512×512 logo mark (schema `logo`, apple-touch-icon). Replaced by the real logo when we get one.
import sharp from 'sharp';
import { brandColor, accentColor, initials, esc } from '../lib/brand';

export async function GET() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512">
  <rect width="512" height="512" rx="96" fill="${brandColor}"/>
  <rect x="96" y="400" width="320" height="16" rx="8" fill="${accentColor}"/>
  <text x="256" y="320" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="220" fill="#ffffff" text-anchor="middle">${esc(initials)}</text>
</svg>`;
  return new Response(await sharp(Buffer.from(svg)).png().toBuffer(), { headers: { 'Content-Type': 'image/png' } });
}
