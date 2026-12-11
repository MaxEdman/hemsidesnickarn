#!/usr/bin/env python3
"""List the next outreach candidates from ALL lead files (every region/industry):
leads with a website and a published email address that are not yet contacted,
skipped or on the do-not-contact list, joined with the automated pre-check
(leads/prefilter.json, made by scout/prefilter.py).

    python3 scout/next_candidates.py [--limit 25]     # ready: honest pitch + AB evidence
    python3 scout/next_candidates.py --all            # every un-used lead with email
    python3 scout/next_candidates.py --stats          # pool counts only

Ready candidates are sorted: pitch A (outdated site) before B (visibility gaps),
then org.nr evidence before name evidence, then number of observations, then score.
The last line is always: "# <ready> ready, <unchecked> unchecked, <pool> in pool".
"""
import argparse, csv, json, re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"
BAD = re.compile(r"(exempel|example|email\.se|@dev\d|hosting\.|sentry|wix|wordpress|\.png|\.jpg|%)", re.I)
# Free-mail is fine only if the company's own site publishes it; we prefer own-domain.
LEAD_COLS = {"name", "website", "place_id", "site_status"}


def dom(u):
    h = urlparse(u if "//" in u else "http://" + u).hostname or ""
    return h.lower().removeprefix("www.") if hasattr(h, "removeprefix") else re.sub(r"^www\.", "", h.lower())


def rows(p):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []


def lead_files():
    for p in sorted(LEADS.glob("*.csv")):
        with open(p, encoding="utf-8") as f:
            head = set(next(csv.reader(f), []))
        if LEAD_COLS <= head:
            yield p


def norm_name(n):
    return re.sub(r"\W", "", (n or "").lower())[:12]


def used_sets():
    used_dom, used_pid, used_mail = set(), set(), set()
    for f in ["contacted.csv", "skipped.csv", "do-not-contact.csv"]:
        for r in rows(ROOT / "outreach" / f):
            for k in ("domain", "email", "email_or_domain"):
                v = (r.get(k) or "").lower().strip()
                if v:
                    if "@" in v:
                        used_mail.add(v); used_dom.add(v.split("@")[1])
                    else:
                        used_dom.add(v.removeprefix("www."))
            if r.get("place_id"):
                used_pid.add(r["place_id"])
    names = {norm_name(r.get("company")) for f in ["contacted.csv", "skipped.csv"] for r in rows(ROOT / "outreach" / f)}
    return used_dom, used_pid, used_mail, names


def load_pool():
    """All un-used leads with a reachable site and a published email, deduped by place_id and domain."""
    emails = {}
    for f in sorted(LEADS.glob("emails_*.json")):
        emails.update(json.load(open(f, encoding="utf-8")))
    used_dom, used_pid, used_mail, names_done = used_sets()
    out, seen_pid, seen_dom = [], set(), set()
    for path in lead_files():
        region = path.stem.split("_")[0]
        for r in rows(path):
            if r.get("visual") == "exclude" or r.get("site_status") != "site":
                continue
            pid, d = r["place_id"], dom(r["website"])
            if pid in seen_pid or d in seen_dom or pid in used_pid or d in used_dom:
                continue
            em = [e for e in emails.get(pid, {}).get("emails", []) if not BAD.search(e)]
            if not em or any(e.lower() in used_mail for e in em) or norm_name(r["name"]) in names_done:
                continue
            own = [e for e in em if e.split("@")[1].lower() in d or d in e.split("@")[1].lower()]
            seen_pid.add(pid); seen_dom.add(d)
            out.append({"score": int(r.get("score") or 0), "name": r["name"], "website": r["website"], "domain": d,
                        "emails": own or em, "phone": r.get("phone", ""), "address": r.get("address", ""),
                        "region": r.get("region") or region, "type": r.get("type", ""), "term": r.get("term", ""),
                        "rating": r.get("rating", ""), "reviews": r.get("reviews", ""), "place_id": pid,
                        "issues": r.get("issues", ""), "visual_note": r.get("visual_note", "")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    pool = load_pool()
    pre = json.load(open(LEADS / "prefilter.json", encoding="utf-8")) if (LEADS / "prefilter.json").exists() else {}
    unchecked = [c for c in pool if c["place_id"] not in pre]
    ready = []
    for c in pool:
        p = pre.get(c["place_id"])
        if p and p["pitch"] and p["ab_evidence"]:
            ready.append({**c, "pitch": p["pitch"], "ab_evidence": p["ab_evidence"], "orgnr": p["orgnr"],
                          "observations": p["obs_a"] + p["obs_b"], "final_url": p["final_url"]})
    ready.sort(key=lambda x: (x["pitch"] != "A", x["ab_evidence"] != "orgnr", -len(x["observations"]), -x["score"]))
    if not a.stats:
        print(json.dumps((pool if a.all else ready)[: a.limit], ensure_ascii=False, indent=1))
    print(f"# {len(ready)} ready, {len(unchecked)} unchecked, {len(pool)} in pool", flush=True)


if __name__ == "__main__":
    main()
