#!/usr/bin/env python3
"""Grow the lead pool: scout the next (industry tier, region) pair from scout/regions.json,
then find published emails and run the automated pre-check. Progress is logged in
scout/expansion_log.csv so every pair is scouted once.

    python3 scout/expand.py              # one step
    python3 scout/expand.py --steps 3    # up to three regions
    python3 scout/expand.py --next       # just print what would be scouted next

Needs GOOGLE_MAPS_API_KEY (env var or .env). Respects the regions.json budget
(max 300 SEK/month on the Places API; requests per calendar month are counted from the log).
    python3 scout/expand.py --budget     # this month's requests, estimated cost and cap
Exit codes: 0 ok, 2 queue exhausted, 3 no API key, 4 monthly cap reached.
"""
import argparse, csv, datetime as dt, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.load(open(ROOT / "scout" / "regions.json", encoding="utf-8"))
LOG = ROOT / "scout" / "expansion_log.csv"
FIELDS = ["date", "region", "preset", "requests", "leads", "with_email", "ready_after"]
sys.path.insert(0, str(ROOT / "scout"))
from scout import PRESETS  # noqa: E402


def log_rows():
    return list(csv.DictReader(open(LOG, encoding="utf-8"))) if LOG.exists() else []


def next_pair():
    done = {(r["region"], r["preset"]) for r in log_rows()}
    for tier in CFG["tiers"]:
        for reg in CFG["regions"]:
            if (reg["name"], tier["preset"]) not in done:
                return tier, reg
    return None, None


def planned_requests(tier, reg):
    return len(PRESETS[tier["preset"]]) * max(1, len(reg.get("subareas", []))) * tier["pages"]


def used_this_month():
    m = dt.date.today().strftime("%Y-%m")
    return sum(int(r["requests"] or 0) for r in log_rows() if r["date"].startswith(m))


def monthly_cap():
    b = CFG["budget"]
    sek_per_req = b["usd_per_1000_requests"] / 1000 * b["sek_per_usd"]
    return b["free_requests_per_month"] + int(b["monthly_budget_sek"] / sek_per_req)


def est_cost_sek(n):
    b = CFG["budget"]
    return max(0, n - b["free_requests_per_month"]) * b["usd_per_1000_requests"] / 1000 * b["sek_per_usd"]


def budget_line():
    used, cap = used_this_month(), monthly_cap()
    return (f"Places API {dt.date.today():%Y-%m}: {used}/{cap} requests, est. cost {est_cost_sek(used):.0f} of "
            f"{CFG['budget']['monthly_budget_sek']} SEK" + (" – OVER 80% OF BUDGET" if used >= 0.8 * cap else ""))


def have_key():
    if os.environ.get("GOOGLE_MAPS_API_KEY"):
        return True
    env = ROOT / ".env"
    return env.exists() and any(l.startswith("GOOGLE_MAPS_API_KEY=") and len(l.strip()) > 20 for l in env.read_text().splitlines())


def ready_count():
    out = subprocess.run([sys.executable, str(ROOT / "scout" / "next_candidates.py"), "--stats"], capture_output=True, text=True).stdout
    m = re.search(r"# (\d+) ready", out)
    return int(m.group(1)) if m else 0


def step():
    tier, reg = next_pair()
    if not tier:
        print("Expansion queue exhausted – add regions or tiers to scout/regions.json"); return 2
    need, used, cap = planned_requests(tier, reg), used_this_month(), monthly_cap()
    if used + need > cap:
        print(f"BUDGET REACHED: {budget_line()}; next step needs ≤{need}. Next: {reg['name']} / {tier['preset']}. "
              "Do not scout more this month – other lead sources are needed."); return 4
    print(f"== Scouting {reg['name']} / {tier['preset']} (≤{need} requests; {used} used this month)")
    cmd = [sys.executable, str(ROOT / "scout" / "scout.py"), tier["preset"], "--city", reg["name"],
           "--pages", str(tier["pages"]), "--skip-known"]
    if reg.get("subareas"):
        cmd += ["--subareas", ",".join(reg["subareas"])]
    r = subprocess.run(cmd, capture_output=True, text=True)
    sys.stderr.write(r.stderr[-1500:])
    if r.returncode != 0:
        print(r.stdout[-1500:]); print("scout.py failed"); return 1
    n_req = int((re.search(r"REQUESTS=(\d+)", r.stderr) or [0, need])[1])
    m = re.search(r"Saved (\d+) leads -> (.+)\.csv", r.stdout)
    leads, with_email = 0, 0
    if m and int(m.group(1)) > 0:
        leads, csv_path = int(m.group(1)), m.group(2) + ".csv"
        e = subprocess.run([sys.executable, str(ROOT / "scout" / "emails.py"), csv_path], capture_output=True, text=True)
        print(e.stdout.strip())
        em = re.search(r"(\d+) of \d+ with email", e.stdout)
        with_email = int(em.group(1)) if em else 0
        pf = subprocess.run([sys.executable, str(ROOT / "scout" / "prefilter.py")], capture_output=True, text=True)
        print(pf.stdout.strip())
    ready = ready_count()
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({"date": dt.date.today().isoformat(), "region": reg["name"], "preset": tier["preset"],
                    "requests": n_req, "leads": leads, "with_email": with_email, "ready_after": ready})
    print(f"== Done: {leads} new leads, {with_email} with email; {ready} ready candidates in total")
    print("== " + budget_line())
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=1)
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--budget", action="store_true")
    a = ap.parse_args()
    if a.budget:
        print(budget_line()); return 0
    if a.next:
        tier, reg = next_pair()
        print(f"{reg['name']} / {tier['preset']} (≤{planned_requests(tier, reg)} requests)" if tier else "queue exhausted")
        return 0
    if not have_key():
        print("GOOGLE_MAPS_API_KEY missing – cannot scout new regions"); return 3
    code = 0
    for _ in range(a.steps):
        code = step()
        if code:
            break
    return code


if __name__ == "__main__":
    sys.exit(main())
