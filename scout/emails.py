"""Find published email addresses on each lead's own website.

Fetches the homepage plus likely contact pages (honest UA), collects mailto:
links and plain-text addresses on the lead's own domain or common free-mail
domains. Writes leads/emails_<date>.json  {place_id: {"emails": [...], "source": url}}.
Usage: python3 scout/emails.py leads/hantverkare_2026-12-08.csv
"""
import csv, json, re, ssl, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html import unescape

UA = "Mozilla/5.0 (compatible; site-quality-check/0.1)"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
CONTACT_HINT = re.compile(r"kontakt|contact|om-oss|omoss|about", re.I)
SKIP = re.compile(r"\.(png|jpe?g|gif|svg|webp)$|example\.|sentry|wixpress|domain\.com|email\.com|yourdomain", re.I)


def fetch(url):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "sv,en"})
    try:
        with urllib.request.urlopen(req, timeout=12, context=ctx) as r:
            raw = r.read(600_000)
            cs = r.headers.get_content_charset() or "utf-8"
            return r.geturl(), raw.decode(cs, "replace")
    except Exception:
        return None, ""


def emails_in(html):
    html = unescape(html).replace("[at]", "@").replace("(at)", "@")
    found = set()
    for m in re.findall(r'mailto:([^"\'?>\s]+)', html, re.I):
        found.add(urllib.parse.unquote(m).strip().lower())
    for m in EMAIL_RE.findall(html):
        found.add(m.lower())
    return {e for e in found if EMAIL_RE.fullmatch(e) and not SKIP.search(e)}


def scan(row):
    url = row["website"]
    final, html = fetch(url)
    if not html:
        return row["place_id"], {"emails": [], "source": None}
    base = final or url
    origin = "{0.scheme}://{0.netloc}/".format(urllib.parse.urlsplit(base))
    pages = [(base, html)]
    if urllib.parse.urlsplit(url).path not in ("", "/"):
        o, h = fetch(origin)
        if h:
            pages.append((o, h))
    links = set()
    for _, h in pages:
        for href in re.findall(r'href=["\']([^"\'#]+)', h, re.I):
            if CONTACT_HINT.search(href):
                full = urllib.parse.urljoin(base, href)
                if urllib.parse.urlsplit(full).netloc == urllib.parse.urlsplit(base).netloc:
                    links.add(full)
    for link in list(links)[:4]:
        o, h = fetch(link)
        if h:
            pages.append((o, h))
    result, source = [], None
    for u, h in pages:
        for e in sorted(emails_in(h)):
            if e not in result:
                result.append(e)
                source = source or u
    return row["place_id"], {"emails": result, "source": source}


def main():
    path = sys.argv[1]
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if r["website"] and r.get("visual") != "exclude" and r.get("site_status", "site") == "site"]
    with ThreadPoolExecutor(12) as ex:
        out = dict(ex.map(scan, rows))
    import os
    stem = os.path.basename(path)[:-4]
    dest = os.path.join(os.path.dirname(path), "emails_" + stem.replace("hantverkare_", "") + ".json")
    json.dump(out, open(dest, "w"), ensure_ascii=False, indent=1)
    print(dest, sum(1 for v in out.values() if v["emails"]), "of", len(out), "with email")


if __name__ == "__main__":
    main()
