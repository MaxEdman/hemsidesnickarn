#!/usr/bin/env python3
"""
Scout local Gothenburg businesses via Google Places API (New) and score
how good a lead each one is for a new website.

Stdlib only (Python 3.9+). Usage:

    export GOOGLE_MAPS_API_KEY=...        # or put it in ../.env
    python3 scout.py hantverkare --plan       # show queries + request count, no API calls
    python3 scout.py hantverkare              # preset: 6 trades x 10 city zones
    python3 scout.py rörmokare elektriker     # specific terms
    python3 scout.py rörmokare --areas districts --pages 3   # deeper: 30 districts x 60 results
    python3 scout.py hantverkare --city Borås --pages 2 --skip-known   # any Swedish city
(Normally run via scout/expand.py, which picks the next region/industry from scout/regions.json.)

Output: ../leads/<query>_<date>.csv (sorted by score) and .json (raw + checks).
"""

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS_DIR = ROOT / "leads"

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ",".join(
    [
        "places.id",
        "places.displayName",
        "places.formattedAddress",
        "places.nationalPhoneNumber",
        "places.websiteUri",
        "places.rating",
        "places.userRatingCount",
        "places.businessStatus",
        "places.primaryType",
        "places.googleMapsUri",
        "nextPageToken",
    ]
)

# Rough bounding box for Göteborgs kommun (results outside are dropped by Google).
GBG_RECT = {
    "low": {"latitude": 57.58, "longitude": 11.70},
    "high": {"latitude": 57.86, "longitude": 12.20},
}

DISTRICTS = [
    "Inom Vallgraven", "Vasastan", "Linnéstaden", "Haga", "Majorna",
    "Kungsladugård", "Masthugget", "Lorensberg", "Heden", "Johanneberg",
    "Krokslätt", "Guldheden", "Örgryte", "Gårda", "Olskroken",
    "Redbergslid", "Kålltorp", "Gamlestaden", "Kortedala", "Bergsjön",
    "Angered", "Lindholmen", "Kvillebäcken", "Backa", "Biskopsgården",
    "Torslanda", "Högsbo", "Västra Frölunda", "Askim", "Tynnered",
]

# Former stadsdelsnämnd areas – coarser, 10 queries per term.
ZONES = [
    "Centrum", "Majorna-Linné", "Örgryte-Härlanda", "Östra Göteborg", "Angered",
    "Askim-Frölunda-Högsbo", "Västra Göteborg", "Lundby", "Norra Hisingen", "Västra Hisingen",
]

PRESETS = {
    "hantverkare": ["rörmokare", "elektriker", "målerifirma", "snickare", "plattsättare", "takläggare"],
    # Tier 2 – more trades (same offert-based site template fits)
    "hantverkare2": ["golvläggare", "murare", "plåtslagare", "glasmästare", "låssmed", "ventilationsfirma", "byggfirma", "markentreprenad"],
    # Tier 3 – other local service companies that sell on quotes
    "lokala-tjanster": ["flyttfirma", "städfirma", "trädgårdsfirma", "bilverkstad", "skorstensfejare"],
}

SOCIAL_DOMAINS = ("facebook.com", "instagram.com", "linktr.ee", "tiktok.com")
BOOKING_DOMAINS = ("bokadirekt.se", "booksy.com", "fresha.com", "timma.se", "zoezi.se")
# Google Business Profile websites were shut down in 2024 – these links are dead.
DEAD_DOMAINS = ("business.site",)
OLD_GENERATORS = ("frontpage", "adobe muse", "iweb", "dreamweaver", "joomla! 1.", "wordpress 3.", "wordpress 4.")

UA = "Mozilla/5.0 (compatible; site-quality-check/0.1)"
THIS_YEAR = dt.date.today().year

# Responses that usually mean "this host refuses automated requests", not "site is dead".
# We respect that and flag the lead for a manual look instead of retrying around it.
BLOCKED_CODES = (400, 401, 403, 406, 429, 503)

# Shops, wholesalers etc. that show up for trade searches but aren't targets.
EXCLUDED_TYPES = {
    "electronics_store", "building_materials_store", "furniture_store", "home_goods_store",
    "home_improvement_store", "hardware_store", "store", "wholesaler", "employment_agency",
    "corporate_office", "department_store", "shopping_mall",
}


class _Redirect308(urllib.request.HTTPRedirectHandler):
    """Python < 3.11 does not follow HTTP 308 (permanent redirect)."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if code == 308:
            code = 307
        return super().redirect_request(req, fp, code, msg, headers, newurl)

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302


# --------------------------------------------------------------------------- env

def load_api_key():
    key = os.environ.get("GOOGLE_MAPS_API_KEY")
    env_file = ROOT / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.strip().startswith("GOOGLE_MAPS_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("Missing GOOGLE_MAPS_API_KEY (env var or gbg-sites/.env)")
    return key


# ------------------------------------------------------------------ Places search

def search_text(api_key, query, page_token=None, rect=GBG_RECT):
    body = {
        "textQuery": query,
        "pageSize": 20,
        "languageCode": "sv",
        "regionCode": "SE",
    }
    if rect:
        body["locationRestriction"] = {"rectangle": rect}
    if page_token:
        body["pageToken"] = page_token
    req = urllib.request.Request(
        SEARCH_URL,
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": FIELDS,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Places API error {e.code}: {e.read().decode(errors='replace')}")


def build_queries(terms, areas, city=None, subareas=None):
    if city:
        return [(t, f"{t} {a} {city}" if a else f"{t} {city}") for t in terms for a in (subareas or [""])]
    if areas == "city":
        return [(t, f"{t} Göteborg") for t in terms]
    places = ZONES if areas == "zones" else DISTRICTS
    return [(t, f"{t} {d} Göteborg") for t in terms for d in places]


def collect_places(api_key, queries, pages, rect=GBG_RECT):
    places, requests_made = {}, 0
    for term, q in queries:
        token = None
        for _ in range(pages):
            data = search_text(api_key, q, token, rect)
            requests_made += 1
            for p in data.get("places", []):
                p.setdefault("_term", term)
                places.setdefault(p["id"], p)
            token = data.get("nextPageToken")
            if not token:
                break
            time.sleep(0.3)
        print(f"  {q!r}: total unique so far {len(places)}", file=sys.stderr)
    return list(places.values()), requests_made


# --------------------------------------------------------------- website checks

def _fetch(url, verify=True):
    ctx = ssl.create_default_context()
    if not verify:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "sv,en"})
    opener = urllib.request.build_opener(_Redirect308(), urllib.request.HTTPSHandler(context=ctx))
    t0 = time.time()
    with opener.open(req, timeout=12) as r:
        html = r.read(1_500_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
        return r.status, r.geturl(), html, time.time() - t0


def check_website(url):
    """Return dict(status=..., issues=[...], score=int) where score is lead opportunity (0-90)."""
    if not url:
        return {"status": "none", "issues": ["no website"], "score": 70}

    host = urllib.parse.urlparse(url).netloc.lower()
    if any(d in host for d in DEAD_DOMAINS):
        return {"status": "dead", "issues": ["Google business.site (shut down 2024)"], "score": 85}
    if any(d in host for d in SOCIAL_DOMAINS):
        return {"status": "social_only", "issues": [f"website is {host}"], "score": 65}
    if any(d in host for d in BOOKING_DOMAINS):
        return {"status": "booking_only", "issues": [f"website is booking page ({host})"], "score": 40}

    issues, score = [], 0
    try:
        try:
            code, final, html, secs = _fetch(url)
        except urllib.error.URLError as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLError):
                issues.append("invalid SSL certificate")
                score += 25
                code, final, html, secs = _fetch(url, verify=False)
            else:
                raise
    except urllib.error.HTTPError as e:
        if e.code in BLOCKED_CODES:
            return {"status": "unknown", "issues": [f"HTTP {e.code} – blocks automated checks, look manually"], "score": 15}
        if e.code == 404 and urllib.parse.urlparse(url).path not in ("", "/"):
            # Listed deep link is broken – check the homepage instead.
            u = urllib.parse.urlparse(url)
            res = check_website(f"{u.scheme}://{u.netloc}/")
            res["issues"].insert(0, "Google listing links to a 404 page")
            return res
        return {"status": "dead", "issues": [f"HTTP {e.code}"], "score": 80}
    except Exception as e:  # DNS failure, timeout, refused ...
        return {"status": "dead", "issues": [f"unreachable: {type(e).__name__}"], "score": 80}

    low = html.lower()
    if not final.startswith("https://"):
        issues.append("no HTTPS"); score += 20
    if 'name="viewport"' not in low and "name='viewport'" not in low:
        issues.append("not mobile-friendly (no viewport)"); score += 30
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d{2})", low)]
    if years:
        y = max(years)
        if y <= THIS_YEAR - 8:
            issues.append(f"© {y}"); score += 25
        elif y <= THIS_YEAR - 4:
            issues.append(f"© {y}"); score += 12
    gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', low)
    if gen and any(g in gen.group(1) for g in OLD_GENERATORS):
        issues.append(f"old generator: {gen.group(1)}"); score += 15
    if low.count("<table") >= 5 and "<div" not in low[:5000]:
        issues.append("table-based layout"); score += 10
    if secs > 4:
        issues.append(f"slow ({secs:.1f}s)"); score += 8
    if len(re.sub(r"<[^>]+>", " ", low).split()) < 80:
        issues.append("very little content"); score += 10

    return {"status": "site", "issues": issues, "score": min(score, 90), "final_url": final}


def activity_adjustment(p):
    n, r = p.get("userRatingCount") or 0, p.get("rating") or 0
    adj = 0
    if n >= 20: adj += 10
    if r >= 4.3: adj += 5
    if n < 5: adj -= 20  # possibly inactive / tiny
    return adj


# ------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("terms", nargs="+", help='Swedish search term(s), e.g. rörmokare elektriker, or a preset: ' + ", ".join(PRESETS))
    ap.add_argument("--areas", choices=["zones", "districts", "city"], default="zones")
    ap.add_argument("--pages", type=int, default=1, help="result pages per query (1-3, 20 results each)")
    ap.add_argument("--plan", action="store_true", help="print queries and request count, then exit")
    ap.add_argument("--city", help="any Swedish city/municipality, e.g. Borås (no Göteborg bounding box)")
    ap.add_argument("--subareas", default="", help="comma-separated districts within --city for deeper coverage")
    ap.add_argument("--skip-known", action="store_true", help="drop place_ids already present in any leads/*.csv")
    args = ap.parse_args()

    terms = [t for term in args.terms for t in PRESETS.get(term, [term])]
    subareas = [s.strip() for s in args.subareas.split(",") if s.strip()]
    queries = build_queries(terms, args.areas, args.city, subareas)
    if args.plan:
        print("\n".join(q for _, q in queries))
        print(f"\n{len(queries)} queries x up to {args.pages} page(s) = max {len(queries) * args.pages} Text Search requests")
        return

    api_key = load_api_key()
    print(f"Searching {len(queries)} queries...", file=sys.stderr)
    places, n_req = collect_places(api_key, queries, max(1, min(args.pages, 3)), None if args.city else GBG_RECT)
    if args.skip_known:
        known = set()
        for f in LEADS_DIR.glob("*.csv"):
            known |= {r.get("place_id") for r in csv.DictReader(open(f, encoding="utf-8"))}
        places = [p for p in places if p["id"] not in known]
    places = [p for p in places if p.get("businessStatus", "OPERATIONAL") == "OPERATIONAL"]
    n_before = len(places)
    places = [p for p in places if p.get("primaryType", "") not in EXCLUDED_TYPES]
    print(f"Excluded {n_before - len(places)} shops/wholesalers etc.", file=sys.stderr)
    print(f"{len(places)} operational places from {n_req} requests. Checking websites...", file=sys.stderr)

    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        checks = list(ex.map(lambda p: check_website(p.get("websiteUri")), places))

    fetched_at = dt.datetime.now().isoformat(timespec="seconds")
    rows = []
    for p, c in zip(places, checks):
        score = max(0, min(100, c["score"] + activity_adjustment(p)))
        rows.append({
            "score": score,
            "name": p.get("displayName", {}).get("text", ""),
            "type": p.get("primaryType", ""),
            "address": p.get("formattedAddress", ""),
            "phone": p.get("nationalPhoneNumber", ""),
            "website": p.get("websiteUri", ""),
            "site_status": c["status"],
            "issues": "; ".join(c["issues"]),
            "rating": p.get("rating", ""),
            "reviews": p.get("userRatingCount", 0),
            "maps_url": p.get("googleMapsUri", ""),
            "place_id": p["id"],
            "fetched_at": fetched_at,
            "region": args.city or "Göteborg",
            "term": p.get("_term", ""),
        })
    rows.sort(key=lambda r: r["score"], reverse=True)

    LEADS_DIR.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9åäö]+", "-", "-".join(args.terms).lower()).strip("-")
    if args.city:
        slug = re.sub(r"[^a-z0-9]+", "-", args.city.lower().translate(str.maketrans("åäöéü", "aaoeu"))).strip("-") + "-" + slug
    base = LEADS_DIR / f"{slug}_{dt.date.today().isoformat()}"
    print(f"REQUESTS={n_req}", file=sys.stderr)
    with open(f"{base}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["score"])
        w.writeheader(); w.writerows(rows)
    with open(f"{base}.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    by_status = {}
    for r in rows:
        by_status[r["site_status"]] = by_status.get(r["site_status"], 0) + 1
    print(f"\nSaved {len(rows)} leads -> {base}.csv")
    print("Website status:", ", ".join(f"{k}={v}" for k, v in sorted(by_status.items())))
    print("\nTop 15:")
    for r in rows[:15]:
        print(f"  {r['score']:>3}  {r['name'][:40]:<40} {r['site_status']:<12} {r['issues'][:60]}")


if __name__ == "__main__":
    main()
