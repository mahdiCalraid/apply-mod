#!/usr/bin/env python3
"""What the bank says about the search itself, for the learning step.

    python3 jobhunt/report.py            # source/query yield + watchlist suggestions
    python3 jobhunt/report.py --days 14

Yield = how many jobs a source or query produced that ended up in the apply
bucket, got a Claude 'apply' verdict, or were applied to. Queries that keep
yielding nothing are candidates to drop; companies that keep showing up with
good jobs on a public ATS are candidates for the watchlist.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bank  # noqa: E402
from common import config, norm_company  # noqa: E402

ATS_RX = [("greenhouse", r"(?:job-)?boards\.greenhouse\.io/([^/]+)/"),
          ("ashby", r"jobs\.ashbyhq\.com/([^/]+)/"),
          ("lever", r"jobs\.lever\.co/([^/]+)/"),
          ("workday", r"https://([^.]+)\.(wd\d+)\.myworkdayjobs\.com/(?:en-US/)?([^/]+)/")]


def good(r) -> bool:
    t = r.get("triage") or {}
    return r.get("status") in ("applied", "queued", "analyzing", "needs_you") or \
        (t.get("bucket") == "apply" and r.get("status") in ("triaged",))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    args = ap.parse_args()
    data = bank.load()
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)).isoformat()
    rows = [r for r in data["jobs"].values() if r.get("first_seen", "") >= since]

    by_src, by_q = defaultdict(Counter), defaultdict(Counter)
    for r in rows:
        first = (r.get("sources") or [{}])[0]
        src = (first.get("source") or "?").split("/")[0]
        by_src[src]["found"] += 1
        by_src[src]["good"] += good(r)
        if first.get("query"):
            by_q[first["query"]]["found"] += 1
            by_q[first["query"]]["good"] += good(r)

    print(f"## Source yield, last {args.days} days (first source that found each job)")
    for s, c in sorted(by_src.items(), key=lambda x: -x[1]["good"]):
        print(f"  {s:<22} found {c['found']:>4}  good {c['good']:>3}")
    print("\n## Query yield (top and zero-yield)")
    qs = sorted(by_q.items(), key=lambda x: (-x[1]["good"], -x[1]["found"]))
    for q, c in qs[:15]:
        print(f"  {c['good']:>3}/{c['found']:<4} {q}")
    zero = [q for q, c in qs if c["good"] == 0 and c["found"] >= 5]
    if zero:
        print("  zero good out of 5+ found: " + "; ".join(zero[:10]))

    watched = {norm_company(c["company"]) for c in (config("watchlist.json") or {}).get("companies", [])}
    cand = defaultdict(lambda: {"n": 0, "board": None})
    for r in rows:
        if not good(r) or norm_company(r.get("company", "")) in watched:
            continue
        for u in (r.get("url", ""), r.get("apply_url", "")):
            for ats, rx in ATS_RX:
                m = re.search(rx, u or "")
                if m:
                    cand[r["company"]]["board"] = (ats, m.groups())
        cand[r["company"]]["n"] += 1
    sugg = sorted(((c, v) for c, v in cand.items() if v["n"] >= 2 or v["board"]), key=lambda x: -x[1]["n"])
    print("\n## Watchlist suggestions (good jobs at companies not yet watched)")
    for c, v in sugg[:15]:
        print(f"  {c}: {v['n']} good job(s); board {v['board'] or 'unknown (find its ATS)'}")
    st = Counter(r.get("status") for r in data["jobs"].values())
    print("\n## Bank status: " + ", ".join(f"{k} {v}" for k, v in st.most_common()))


if __name__ == "__main__":
    main()
