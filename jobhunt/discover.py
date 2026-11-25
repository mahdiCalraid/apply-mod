#!/usr/bin/env python3
"""One discovery run: every scripted source -> job bank -> rule triage.

    python3 jobhunt/discover.py                       # all sources, last 7 days
    python3 jobhunt/discover.py --window day          # for runs every few hours
    python3 jobhunt/discover.py --sources ats,boards --quiet
    python3 jobhunt/discover.py --dry-run             # fetch and score, write nothing

Scripted sources (public APIs and feeds; no login, no API keys):
  ats     company boards in jobhunt/config/watchlist.json
          (Greenhouse, Ashby, Lever, SmartRecruiters, Workday)
  boards  Himalayas, Jobicy, RemoteOK and the RSS feeds in queries.json
  hn      Hacker News "Who is hiring" (monthly thread, via the Algolia API)

Every run also writes a browser plan (the next LinkedIn searches and job
sites for Claude to read in the user's own browser, one page at a time) to the
run receipt; those results land via `bank.py add` / `bank.py add-tsv`, as
skills/job-hunt/DISCOVER.md describes. Nothing here touches LinkedIn.

Writes _jobbank/jobs.json, _jobbank/BANK.md, _jobbank/state.json and a
receipt in _jobbank/runs/ (paths relative to the workspace).
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "sources"))

import bank  # noqa: E402
import triage as triage_mod  # noqa: E402
from common import BANK_DIR, RUNS_DIR, config, load_json, now_iso, save_json  # noqa: E402

STATE_FILE = os.path.join(BANK_DIR, "state.json")
LOCK_FILE = os.path.join(BANK_DIR, ".discover.lock")
ALL_SOURCES = ("ats", "boards", "hn")
LI_WINDOWS = {"day": "r86400", "week": "r604800", "month": "r2592000"}


def linkedin_combos(lb: dict) -> list:
    phrases = sorted(lb.get("phrases", []), key=lambda x: x.get("p", 9))
    combos = []
    for ph in phrases:
        for loc in lb.get("locations", []):
            combos.append({"id": f"{ph['q']}@{loc.get('name', loc.get('location', ''))}", "keywords": ph["q"],
                           "location": loc.get("location", ""), "remote": bool(loc.get("remote")),
                           "distance": str(loc.get("distance", "") or "")})
    return combos


def linkedin_search_url(combo: dict, window: str) -> str:
    params = {"keywords": combo["keywords"], "location": combo["location"],
              "f_TPR": LI_WINDOWS.get(window, window), "sortBy": "DD"}
    if combo.get("remote"):
        params["f_WT"] = "2"
    if combo.get("distance"):
        params["distance"] = combo["distance"]
    return "https://www.linkedin.com/jobs/search/?" + urllib.parse.urlencode(params)


def browser_plan(q: dict, state: dict, window: str, advance: bool) -> dict:
    """The next few LinkedIn searches (rotating, so every phrase gets its turn
    across cycles) plus the user's other browser sites. Claude runs these in
    the user's browser at a human pace; this function only builds the list."""
    lb = q.get("linkedin_browser") or {}
    combos = linkedin_combos(lb)
    per_cycle = ((config("caps.json", {}) or {}).get("per_cycle") or {})
    n = max(0, int(per_cycle.get("linkedin_searches", lb.get("searches_per_cycle", 4))))
    plan = {"linkedin": [], "sites": []}
    if combos and n:
        cursor = state.get("linkedin_cursor", 0) % len(combos)
        ordered = combos[cursor:] + combos[:cursor]
        for c in ordered[:n]:
            plan["linkedin"].append({"id": c["id"], "url": linkedin_search_url(c, window)})
        if advance:
            state["linkedin_cursor"] = (cursor + min(n, len(combos))) % len(combos)
    for site in q.get("browser_sites", []) or []:
        if site.get("disabled"):
            continue
        for phrase in (site.get("phrases") or [p["q"] for p in lb.get("phrases", [])[:2]]):
            url = site["url"].replace("{q}", urllib.parse.quote_plus(phrase)) \
                .replace("{l}", urllib.parse.quote_plus(site.get("l", "")))
            plan["sites"].append({"source": site.get("name", "browser"), "query": phrase, "url": url})
    return plan


def acquire_lock():
    os.makedirs(BANK_DIR, exist_ok=True)
    if os.path.exists(LOCK_FILE) and time.time() - os.path.getmtime(LOCK_FILE) < 3600:
        raise SystemExit("Another discovery run holds _jobbank/.discover.lock (under 1 h old). Not starting.")
    with open(LOCK_FILE, "w") as fh:
        fh.write(str(os.getpid()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sources", default=",".join(ALL_SOURCES))
    ap.add_argument("--window", default="week", choices=("day", "week", "month"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    wanted = [s.strip() for s in args.sources.split(",") if s.strip()]

    log_lines = []

    def log(msg):
        log_lines.append(msg)
        if not args.quiet:
            print(msg, flush=True)

    q = config("queries.json", required=True)
    sc = config("scoring.json", required=True)
    if not args.dry_run:
        acquire_lock()
    try:
        run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        include = re.compile(sc.get("title_include") or ".", re.I)
        exclude = re.compile(sc["title_exclude"], re.I) if sc.get("title_exclude") else None
        data = bank.load()
        idx = bank.history_index()
        scorer = triage_mod.Scorer(cfg=sc)
        state = load_json(STATE_FILE, {}) or {}
        receipt = {"run_id": run_id, "started_at": now_iso(), "window": args.window, "dry_run": args.dry_run,
                   "sources": {}, "new_keys": []}

        def land(name, jobs, extra=None):
            counts = bank.upsert(data, jobs, source=name, idx=idx)
            new_keys = counts.pop("new_keys")
            tri = triage_mod.triage(data, keys=set(new_keys), scorer=scorer)
            receipt["sources"][name] = {"fetched": len(jobs), **counts, "triage": tri, **(extra or {})}
            receipt["new_keys"] += new_keys
            if not args.dry_run:
                bank.save(data)
            log(f"== {name}: {len(jobs)} fetched, {counts['new']} new, {counts['merged']} merged, "
                f"{counts['already_applied'] + counts['already_seen']} already in history; triage {tri}")

        def guarded(name, fn):
            try:
                land(name, fn())
            except Exception as exc:  # one failing board never stops the run
                receipt["sources"][name] = {"error": f"{type(exc).__name__}: {str(exc)[:120]}"}
                log(f"== {name}: failed {type(exc).__name__}: {str(exc)[:80]}")

        if "ats" in wanted:
            import ats
            wl = (config("watchlist.json") or {}).get("companies", [])
            if wl:
                res = ats.run(wl, include, exclude, spacing=1.0, log=log,
                              search_terms=q.get("ats_search_terms") or ("",))
                land("ats", res["jobs"], {"companies": len(wl), "failures": res["failures"]})
            else:
                log("== ats: watchlist is empty; skipped")

        if "boards" in wanted:
            import boards
            hz, jb, rk = q.get("himalayas") or {}, q.get("jobicy") or {}, q.get("remoteok") or {}
            if hz.get("queries") and hz.get("enabled", True):
                guarded("himalayas", lambda: boards.himalayas(hz["queries"], include, exclude,
                                                              country=hz.get("country", ""),
                                                              allowed=hz.get("allowed_restrictions", ())))
            if jb.get("tags") and jb.get("enabled", True):
                guarded("jobicy", lambda: boards.jobicy(jb["tags"], include, exclude, geo=jb.get("geo", "")))
            if rk.get("tags") and rk.get("enabled", True):
                guarded("remoteok", lambda: boards.remoteok(rk["tags"], include, exclude))
            feeds = [f for f in q.get("rss", []) or [] if not f.get("disabled")]
            if feeds:
                guarded("rss", lambda: boards.rss(feeds, include, exclude))

        if "hn" in wanted:
            import boards
            hn = q.get("hn") or {}
            month = dt.date.today().strftime("%Y-%m")
            if hn.get("terms") and hn.get("enabled", True) and (state.get("hn_month") != month or args.window != "day"):
                guarded("hn_whoishiring", lambda: boards.hn_who_is_hiring(
                    hn["terms"], location_terms=hn.get("location_terms") or ("remote",)))
                if "error" not in receipt["sources"].get("hn_whoishiring", {}):
                    state["hn_month"] = month

        receipt["browser_plan"] = browser_plan(q, state, args.window, advance=not args.dry_run)
        receipt["finished_at"] = now_iso()
        new = set(receipt["new_keys"])
        top = [r for r in bank.select(data, ["triaged"], "apply") if r["key"] in new]
        receipt["new_apply_bucket"] = [bank.one_line(r) for r in top[:25]]
        if not args.dry_run:
            state["last_run"] = receipt["finished_at"]
            save_json(STATE_FILE, state)
            save_json(os.path.join(RUNS_DIR, f"{run_id}.json"), {**receipt, "log": log_lines})
            bank.export_md(data)
        print(f"\nRun {run_id}{' (dry run, nothing written)' if args.dry_run else ''}: "
              f"{len(new)} new jobs; {len(top)} new in the apply bucket.")
        for line in receipt["new_apply_bucket"][:15]:
            print("  " + line)
        bp = receipt["browser_plan"]
        if bp["linkedin"] or bp["sites"]:
            print(f"Browser plan for Claude (DISCOVER.md B): {len(bp['linkedin'])} LinkedIn searches, "
                  f"{len(bp['sites'])} site searches; see the run receipt.")
        return receipt
    finally:
        if not args.dry_run and os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)


if __name__ == "__main__":
    main()
