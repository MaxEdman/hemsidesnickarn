#!/usr/bin/env python3
"""List the next outreach candidates: leads with a published email address that are
not yet contacted, skipped or on the do-not-contact list. Highest score first.

    python3 scout/next_candidates.py [--limit 25]
"""
import argparse, csv, json, re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
BAD = re.compile(r"(exempel|example|email\.se|@dev\d|hosting\.|sentry|wix|wordpress|\.png|\.jpg|%)", re.I)

def dom(u):
    h = urlparse(u if "//" in u else "http://" + u).hostname or ""
    return h.lower().removeprefix("www.")

def rows(p):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=25); a = ap.parse_args()
    leads = rows(sorted((ROOT / "leads").glob("hantverkare_*.csv"))[-1])
    emails = {}
    for f in sorted((ROOT / "leads").glob("emails_*.json")):
        emails.update(json.load(open(f, encoding="utf-8")))
    used_dom, used_pid, used_mail = set(), set(), set()
    for f in ["contacted.csv", "skipped.csv", "do-not-contact.csv"]:
        for r in rows(ROOT / "outreach" / f):
            for k in ("domain", "email", "email_or_domain"):
                v = (r.get(k) or "").lower().strip()
                if v:
                    (used_mail if "@" in v else used_dom).add(v)
                    if "@" in v: used_dom.add(v.split("@")[1])
            if r.get("place_id"): used_pid.add(r["place_id"])
    names_done = {re.sub(r"\W", "", (r.get("company") or "").lower())[:12]
                  for f in ["contacted.csv", "skipped.csv"] for r in rows(ROOT / "outreach" / f)}
    out = []
    for r in leads:
        if r.get("visual") == "exclude" or r["site_status"] != "site": continue
        em = [e for e in emails.get(r["place_id"], {}).get("emails", []) if not BAD.search(e)]
        d = dom(r["website"])
        if not em or r["place_id"] in used_pid or d in used_dom: continue
        if re.sub(r"\W", "", r["name"].lower())[:12] in names_done: continue
        if any(e.lower() in used_mail for e in em): continue
        own = [e for e in em if e.split("@")[1].lower() in d or d in e.split("@")[1].lower()]
        out.append({"score": int(r["score"] or 0), "name": r["name"], "website": r["website"], "domain": d,
                    "emails": own or em, "phone": r["phone"], "address": r["address"], "type": r["type"],
                    "rating": r["rating"], "reviews": r["reviews"], "place_id": r["place_id"],
                    "issues": r["issues"], "visual_note": r.get("visual_note", "")})
    out.sort(key=lambda x: -x["score"])
    print(json.dumps(out[: a.limit], ensure_ascii=False, indent=1))
    print(f"# {len(out)} candidates remaining", flush=True)

if __name__ == "__main__":
    main()
