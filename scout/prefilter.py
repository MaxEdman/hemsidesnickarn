#!/usr/bin/env python3
"""Automated pre-check of candidate websites, so the outreach agent only spends time
on leads that have an honest pitch and evidence of being an aktiebolag.

For every lead with a website + published email (not yet in leads/prefilter.json, or
checked > 30 days ago) it fetches the homepage + up to 2 contact/about pages (honest UA)
and records:
  - obs_a: "outdated" observations (no HTTPS, no mobile viewport, old ©, old generator,
           broken å/ä/ö, lorem ipsum, table layout)
  - obs_b: "visibility" observations (no meta description, generic/empty <title>,
           no schema.org business markup, no <h1>)
  - orgnr: Swedish org.nr found on the site (5xxxxx-xxxx = aktiebolag)
  - ab_evidence: "orgnr" | "name" (" AB"/"Aktiebolag" in the Google or site name) | ""
  - pitch: "A" (≥1 outdated obs), "B" (≥2 visibility obs), or "" (no honest pitch)
Each observation is a ready Swedish phrase the agent may use AFTER re-verifying it.

    python3 scout/prefilter.py            # all un-checked candidates
    python3 scout/prefilter.py --max 300  # cap number of sites fetched this run
"""
import argparse, csv, datetime as dt, json, re, ssl, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "leads" / "prefilter.json"
UA = "gbg-sites-research/1.0 (+https://hemsidesnickarn.se)"
YEAR = dt.date.today().year
SUB_HINT = re.compile(r"kontakt|contact|om-oss|omoss|about|foretaget|företaget", re.I)
OLD_GEN = ("frontpage", "adobe muse", "iweb", "dreamweaver", "joomla! 1.", "wordpress 3.", "wordpress 4.", "sitevision 3", "homestead")
BIZ_TYPES = re.compile(r'"@type"\s*:\s*\[?\s*"(LocalBusiness|HomeAndConstructionBusiness|Plumber|Electrician|RoofingContractor|'
                       r'GeneralContractor|HousePainter|Locksmith|HVACBusiness|MovingCompany|AutoRepair|ProfessionalService|Organization|Corporation)"', re.I)
GENERIC_TITLES = {"", "hem", "home", "startsida", "start", "välkommen", "valkommen", "welcome", "index", "untitled", "ny sida"}
ORGNR = re.compile(r"(?<!\d)(5\d{5})\s?[-–]?\s?(\d{4})(?!\d)")
CHALLENGE = re.compile(r"cf-chl|challenge-platform|just a moment\.\.\.|captcha|sgcaptcha", re.I)


def fetch(url):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "sv,en"})
    try:
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            raw = r.read(1_500_000)
            return r.status, r.geturl(), raw.decode(r.headers.get_content_charset() or "utf-8", "replace"), None
    except urllib.error.HTTPError as e:
        return e.code, url, "", f"HTTP {e.code}"
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), ssl.SSLError):
            return 0, url, "", "ssl"
        return 0, url, "", type(e.reason).__name__ if hasattr(e, "reason") else "error"
    except Exception as e:
        return 0, url, "", type(e).__name__


def text_of(html):
    html = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def check(lead):
    url = lead["website"]
    code, final, html, err = fetch(url)
    res = {"checked": dt.date.today().isoformat(), "final_url": final, "obs_a": [], "obs_b": [],
           "orgnr": "", "ab_evidence": "", "pitch": "", "error": ""}
    if err == "ssl":
        res["obs_a"].append("sajtens säkerhetscertifikat är ogiltigt, så webbläsare varnar besökare för att sidan inte är säker")
        u = urllib.parse.urlsplit(url)
        code, final, html, err = fetch(f"http://{u.netloc}{u.path or '/'}")
    if not html or (CHALLENGE.search(html[:20000]) and len(text_of(html)) < 400):
        res["error"] = err or "blocked/challenge or empty"
        if res["obs_a"]:
            res["pitch"] = "A"
        return lead["place_id"], res
    low = html.lower()
    head = low[: low.find("</head>")] if "</head>" in low else low[:20000]

    # ---- A: outdated
    if not final.startswith("https://"):
        res["obs_a"].append("sidan saknar krypterad anslutning (https), så webbläsare som Chrome visar \"Inte säker\" i adressfältet")
    if not re.search(r"<meta[^>]+name=[\"']?viewport", low):
        res["obs_a"].append("sidan inte är anpassad för mobilen – på en telefon visas datorversionen i miniatyr")
    years = [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d{2})", low)]
    if years and max(years) <= YEAR - 4:
        res["obs_a"].append(f"sidfoten fortfarande säger © {max(years)}, vilket får sajten att se ouppdaterad ut")
    gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', low)
    if gen and any(g in gen.group(1) for g in OLD_GEN):
        res["obs_a"].append(f"sajten är byggd med ett äldre verktyg ({gen.group(1).strip()})")
    if re.search(r"Ã¤|Ã¶|Ã¥|Ã„|Ã–|Ã…", html):
        res["obs_a"].append("bokstäverna å, ä och ö visas som konstiga tecken på delar av sidan")
    if "lorem ipsum" in low:
        res["obs_a"].append("det ligger kvar platshållartext (\"Lorem ipsum\") på sajten")
    if low.count("<table") >= 5 and "<div" not in low[:5000]:
        res["obs_a"].append("sidan är byggd med en gammal tabellayout")
    if "<embed" in low and ".swf" in low:
        res["obs_a"].append("sajten använder Flash, som inte längre fungerar i någon webbläsare")

    # ---- B: visibility
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    title = unescape(m.group(1)).strip() if m else ""
    if title.lower().strip(" -|–") in GENERIC_TITLES or len(title) < 4:
        shown = f'"{title}"' if title else "tom"
        res["obs_b"].append(f"startsidans titel (det Google visar som rubrik i sökresultatet) är {shown} och säger inte vad ni gör eller var")
    if not re.search(r"<meta[^>]+name=[\"']?description[\"']?[^>]+content=[\"'][^\"']{20,}", head) and \
       not re.search(r"<meta[^>]+content=[\"'][^\"']{20,}[\"'][^>]+name=[\"']?description", head):
        res["obs_b"].append("startsidan saknar en sökbeskrivning (meta description), så Google får gissa vilken text som ska visas under er rubrik")
    if not BIZ_TYPES.search(html):
        res["obs_b"].append("sajten saknar strukturerad företagsinformation (schema.org) som talar om för Google och AI-tjänster vad ni gör, var ni finns och hur man når er")
    if "<h1" not in low and len(text_of(html).split()) > 150:  # only when content is server-rendered
        res["obs_b"].append("startsidan saknar en huvudrubrik (h1) som berättar vad ni gör")

    # ---- AB evidence: homepage + a couple of contact/about pages
    texts = [text_of(html)]
    base = final or url
    links = []
    for href in re.findall(r'href=["\']([^"\'#]+)', html, re.I):
        full = urllib.parse.urljoin(base, href)
        if SUB_HINT.search(href) and urllib.parse.urlsplit(full).netloc == urllib.parse.urlsplit(base).netloc and full not in links:
            links.append(full)
    for link in links[:2]:
        _, _, h, _ = fetch(link)
        if h:
            texts.append(text_of(h))
    alltext = " ".join(texts)
    nums = ORGNR.findall(alltext)
    if nums:
        res["orgnr"] = f"{nums[0][0]}-{nums[0][1]}"
        res["ab_evidence"] = "orgnr"
    elif re.search(r"\bAB\b|aktiebolag", lead["name"], re.I):
        res["ab_evidence"] = "name"
    else:
        # "<Company name> AB" on the site itself, where the phrase contains the company's own first word
        words = [w for w in re.findall(r"\w{4,}", lead["name"].lower()) if w not in ("göteborg", "goteborg", "bygg", "måleri", "service")]
        for m in re.finditer(r"([\w&.\- ]{3,50})\s(?:AB|Aktiebolag)\b", title + " " + alltext):
            if words and words[0] in m.group(1).lower():
                res["ab_evidence"] = "name"; break

    res["pitch"] = "A" if res["obs_a"] else ("B" if len(res["obs_b"]) >= 2 else "")
    return lead["place_id"], res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--max", type=int, default=100000); a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "scout"))
    from next_candidates import load_pool
    cache = json.load(open(OUT, encoding="utf-8")) if OUT.exists() else {}
    cutoff = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    todo = [c for c in load_pool() if c["place_id"] not in cache or cache[c["place_id"]]["checked"] < cutoff][: a.max]
    print(f"prefilter: checking {len(todo)} sites...", file=sys.stderr)
    with ThreadPoolExecutor(12) as ex:
        for i, (pid, res) in enumerate(ex.map(check, todo), 1):
            cache[pid] = res
            if i % 50 == 0:
                json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
                print(f"  {i}/{len(todo)}", file=sys.stderr)
    json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    done = [cache[c["place_id"]] for c in todo]
    print(f"prefilter: {len(done)} checked; pitch A={sum(r['pitch']=='A' for r in done)} "
          f"B={sum(r['pitch']=='B' for r in done)}; with AB evidence={sum(bool(r['ab_evidence']) for r in done)}")


if __name__ == "__main__":
    main()
