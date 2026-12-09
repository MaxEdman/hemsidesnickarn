#!/usr/bin/env python3
"""
Screenshot lead websites (desktop + mobile) and combine them into contact sheets
for visual review.

    .venv/bin/python scout/screenshot.py leads/hantverkare_2026-12-08.json --select flagged
    .venv/bin/python scout/screenshot.py leads/hantverkare_2026-12-08.json --select ok --min-reviews 10

Output: leads/screens/<date>/NNN_<slug>.jpg (one per site: desktop left, mobile right)
        leads/screens/<date>/sheet_XX.jpg  (4 sites per sheet, numbered)
        leads/screens/<date>/index.json    (number -> place_id, name, url, final_url, error)

Uses Playwright's default (headless) user agent – sites that refuse it are
recorded as errors and left for manual review.
"""

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
DESKTOP = {"width": 1280, "height": 800}
MOBILE = {"width": 390, "height": 844}
TILE_W, TILE_H = 1000, 560          # one site tile
CONCURRENCY = 4


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def select_rows(rows, mode, min_reviews):
    if mode == "flagged":
        sel = [r for r in rows if (r["site_status"] == "site" and r["issues"]) or r["site_status"] == "unknown"]
    elif mode == "ok":
        sel = [r for r in rows if r["site_status"] == "site" and not r["issues"]]
    else:
        sel = [r for r in rows if r["website"] and r["site_status"] in ("site", "unknown")]
    sel = [r for r in sel if (r["reviews"] or 0) >= min_reviews]
    return sel


async def shoot(browser, url, viewport, mobile, path):
    ctx = await browser.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile,
                                    device_scale_factor=1, locale="sv-SE")
    page = await ctx.new_page()
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(2500)  # let fonts/images/cookie banners settle
        final = page.url
        await page.screenshot(path=str(path), full_page=False)
        return final
    finally:
        await ctx.close()


async def process(browser, sem, n, row, out):
    async with sem:
        base = out / f"{n:03d}_{slugify(row['name'])}"
        d, m = base.with_suffix(".d.png"), base.with_suffix(".m.png")
        rec = {"n": n, "name": row["name"], "place_id": row["place_id"], "url": row["website"],
               "final_url": None, "error": None}
        try:
            rec["final_url"] = await shoot(browser, row["website"], DESKTOP, False, d)
            await shoot(browser, row["website"], MOBILE, True, m)
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:120]}"
        compose(n, row, d, m, base.with_suffix(".jpg"), rec["error"])
        for f in (d, m):
            f.unlink(missing_ok=True)
        print(f"  {n:03d} {row['name'][:40]} {'ERR ' + rec['error'] if rec['error'] else 'ok'}", file=sys.stderr)
        return rec


def compose(n, row, d, m, out, error):
    tile = Image.new("RGB", (TILE_W, TILE_H), "white")
    draw = ImageDraw.Draw(tile)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
    except OSError:
        font = ImageFont.load_default()
    draw.rectangle([0, 0, TILE_W, 30], fill="#222")
    draw.text((8, 5), f"#{n}  {row['name'][:60]}", fill="white", font=font)
    if error or not d.exists():
        draw.text((20, 60), f"ERROR: {error}", fill="red", font=font)
    else:
        dimg = Image.open(d).convert("RGB")
        dimg.thumbnail((760, 520))
        tile.paste(dimg, (5, 35))
        if m.exists():
            mimg = Image.open(m).convert("RGB")
            mimg.thumbnail((225, 520))
            tile.paste(mimg, (TILE_W - mimg.width - 5, 35))
    tile.save(out, "JPEG", quality=72)


def make_sheets(out, tiles):
    for i in range(0, len(tiles), 4):
        sheet = Image.new("RGB", (TILE_W * 2, TILE_H * 2), "#888")
        for j, t in enumerate(tiles[i:i + 4]):
            sheet.paste(Image.open(t), ((j % 2) * TILE_W, (j // 2) * TILE_H))
        sheet.save(out / f"sheet_{i // 4:02d}.jpg", "JPEG", quality=70)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("leads_json")
    ap.add_argument("--select", choices=["flagged", "ok", "all"], default="flagged")
    ap.add_argument("--min-reviews", type=int, default=0)
    ap.add_argument("--out", default=None, help="output dir (default leads/screens/<select>)")
    args = ap.parse_args()

    rows = json.load(open(args.leads_json, encoding="utf-8"))
    sel = select_rows(rows, args.select, args.min_reviews)
    out = Path(args.out) if args.out else ROOT / "leads" / "screens" / args.select
    out.mkdir(parents=True, exist_ok=True)
    print(f"Screenshotting {len(sel)} sites -> {out}", file=sys.stderr)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        sem = asyncio.Semaphore(CONCURRENCY)
        recs = await asyncio.gather(*(process(browser, sem, n, r, out) for n, r in enumerate(sel)))
        await browser.close()

    json.dump(recs, open(out / "index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    tiles = sorted(out.glob("[0-9][0-9][0-9]_*.jpg"))
    make_sheets(out, tiles)
    print(f"Done: {len(tiles)} tiles, {(len(tiles) + 3) // 4} sheets, "
          f"{sum(1 for r in recs if r['error'])} errors", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
