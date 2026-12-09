// Generates og.png (1200×630) and logo.png (512×512) for the brand site. Run: node make-images.mjs
import { createRequire } from 'node:module';
const sharp = createRequire(import.meta.url)('../site/node_modules/sharp');
const mark = (x, y, s) => `<g transform="translate(${x},${y}) scale(${s})"><path d="M14 4l6 6-3 3-6-6zM11 7l-8 8 3 3 8-8" fill="none" stroke="#f4b400" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g>`;
const og = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"><rect width="1200" height="630" fill="#222"/><rect y="600" width="1200" height="30" fill="#f4b400"/>
<rect x="80" y="80" width="120" height="120" rx="24" fill="#333"/>${mark(104, 104, 3)}
<text x="230" y="160" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="52" fill="#fff">Hemsidesnickarn</text>
<text x="80" y="330" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="64" fill="#fff">Hemsidor för hantverkare</text>
<text x="80" y="410" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="64" fill="#f4b400">som syns på Google och i AI</text>
<text x="80" y="520" font-family="Helvetica, Arial, sans-serif" font-size="38" fill="#ffffff" fill-opacity=".8">Göteborg · Från 199 kr/mån · Ingen bindningstid</text></svg>`;
const logo = `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"><rect width="512" height="512" rx="96" fill="#222"/>${mark(112, 112, 12)}</svg>`;
await sharp(Buffer.from(og)).png({ compressionLevel: 9 }).toFile('public/og.png');
await sharp(Buffer.from(logo)).png().toFile('public/logo.png');
console.log('ok');
