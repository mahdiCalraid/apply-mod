#!/usr/bin/env python3
"""The job bank: one JSON file of every job any source has found.

    python3 jobhunt/bank.py add FILE.json|-   [--source NAME --query Q]
    python3 jobhunt/bank.py list [--status new,triaged] [--bucket apply] [--min-score 60] [--limit 30]
    python3 jobhunt/bank.py show KEY
    python3 jobhunt/bank.py set KEY STATUS ["note"] [--folder SLUG]
    python3 jobhunt/bank.py verdict KEY apply|review|skip "reason" [--score N]
    python3 jobhunt/bank.py add-tsv FILE.tsv [--source linkedin_browser --query Q --remote]
    python3 jobhunt/bank.py sync-history      # re-mark jobs already in _applications / logs
    python3 jobhunt/bank.py mark-stale [--days 30]
    python3 jobhunt/bank.py export            # writes _jobbank/BANK.md
    python3 jobhunt/bank.py stats

A record needs at least title + company + (url or linkedin_id). Everything
else is optional. Dedupe order: exact key, then company+title already in the
bank, then the application history (_applications/, the optional saved-jobs
log, _logs/OPPORTUNITY_PIPELINE.md). Paths are relative to the workspace (the
folder that holds jobhunt/ and apply_mod/).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (BANK_FILE, BANK_DIR, ROOT, linkedin_id, load_json, norm_company,  # noqa: E402
                    norm_title, norm_url, now_iso, save_json, url_key)

STATUSES = ("new", "triaged", "queued", "analyzing", "needs_you", "applied", "skipped",
            "closed", "already_applied", "already_seen", "stale")
OPEN_STATUSES = ("new", "triaged", "queued", "analyzing", "needs_you")
FIELDS = ("title", "company", "location", "workplace", "remote", "url", "apply_url", "ats",
          "salary", "posted_at", "employment_type", "description", "company_url")


# ---------------------------------------------------------------- storage
def load() -> dict:
    data = load_json(BANK_FILE, None)
    if data is None:
        data = {"schema": "jobbank/1", "updated_at": now_iso(), "jobs": {}}
    return data


def save(data: dict) -> None:
    data["updated_at"] = now_iso()
    save_json(BANK_FILE, data)


def make_key(rec: dict) -> str:
    lid = rec.get("linkedin_id") or linkedin_id(rec.get("url", ""))
    if lid:
        return f"li:{lid}"
    if rec.get("ats") and rec.get("ats_job_id"):
        return f"ats:{rec['ats']}:{rec.get('ats_board', '')}:{rec['ats_job_id']}"
    if rec.get("url"):
        return url_key(rec["url"])
    return "ct:" + norm_company(rec.get("company", "")) + "|" + norm_title(rec.get("title", ""))


def pair(rec: dict) -> tuple:
    return norm_company(rec.get("company", "")), norm_title(rec.get("title", ""))


# ---------------------------------------------------------------- history
def applications() -> list:
    """One dict per _applications/<folder>/ (title, company, url, state,
    submitted date), read from checklist.json, posting.md and state.json."""
    out = []
    for folder_path in sorted(glob.glob(os.path.join(ROOT, "_applications", "*", ""))):
        folder_path = folder_path.rstrip(os.sep)
        st = load_json(os.path.join(folder_path, "state.json"), {}) or {}
        job = (load_json(os.path.join(folder_path, "checklist.json"), {}) or {}).get("job") or {}
        title = company = url = ""
        if isinstance(job, dict):
            title, company, url = job.get("title", ""), job.get("company", ""), job.get("url", "")
        posting = os.path.join(folder_path, "posting.md")
        if os.path.exists(posting) and not (title and company and url):
            with open(posting, encoding="utf-8") as fh:
                head = fh.read(3000)
            m = re.match(r"#\s*(.+?)\s+[—–-]\s+(.+)", head)
            if m and not (title and company):
                title, company = m.group(1).strip(), m.group(2).strip()
            mu = re.search(r"^URL:\s*(\S+)", head, re.M)
            url = url or (mu.group(1) if mu else "")
        if not (title or company or url or st):
            continue
        submitted = next((h.get("at", "")[:10] for h in st.get("history", []) or []
                          if h.get("state") == "submitted"), "")
        if st.get("state") == "submitted" and not submitted:
            submitted = (st.get("updated_at") or "")[:10]
        out.append({"folder": os.path.basename(folder_path), "title": title, "company": company, "url": url,
                    "apply_url": st.get("apply_url") or "", "state": st.get("state") or "analyzed",
                    "submitted": submitted})
    return out


def history_index() -> dict:
    """Everything already applied to, skipped or prepared, from the files the
    Apply mod keeps. Returns {"li": {id: ref}, "pair": {(co,title): ref}, "url": {...}}."""
    idx = {"li": {}, "pair": {}, "url": {}}

    def put(ref, company="", title="", url="", lid=""):
        lid = lid or linkedin_id(url)
        if lid:
            idx["li"].setdefault(lid, ref)
        p = (norm_company(company), norm_title(title))
        if all(p):
            idx["pair"].setdefault(p, ref)
        if url and "linkedin.com" not in url:
            idx["url"].setdefault(norm_url(url), ref)

    for app in applications():
        ref = {"where": "_applications", "folder": app["folder"], "state": app["state"]}
        put(ref, app["company"], app["title"], app["url"])
        if app["apply_url"]:
            put(ref, app["company"], app["title"], app["apply_url"])

    # Optional log some saved-jobs sweeps keep: {"jobs": [{"id", "title", "company", "status", "folder"}]}
    saved = load_json(os.path.join(ROOT, "_logs", "saved_jobs_status.json"), {}) or {}
    for j in saved.get("jobs", []):
        ref = {"where": "saved_jobs", "state": j.get("status", ""), "folder": j.get("folder") or ""}
        put(ref, j.get("company", ""), j.get("title", ""), lid=str(j.get("id", "")))

    pipe = os.path.join(ROOT, "_logs", "OPPORTUNITY_PIPELINE.md")
    if os.path.exists(pipe):
        with open(pipe, encoding="utf-8") as fh:
            for row in pipeline_rows(fh.read()):
                m = re.match(r"(.+?)\s+[—–]\s+(.+)", row.get("company_role", ""))
                if not m:
                    continue
                company = re.sub(r"\s*\(.*?\)", "", m.group(1))
                title = re.sub(r"\s*\(.*?\)\s*$", "", m.group(2))
                urls = re.findall(r"https?://[^\s|)\]>]+", row.get("link", "")) or row["urls"]
                ref = {"where": "pipeline", "state": row.get("status", "")}
                put(ref, company, title, urls[0] if urls else "")
    return idx


# Pipeline column names (lower case) -> field. The shipped header is
# | Date | Company — Role | Location | Status | Next action | Follow-up | Link | Notes |;
# older headers are mapped onto the same fields.
PIPELINE_COLUMNS = {
    "date": "date",
    "company — role": "company_role", "company – role": "company_role", "company - role": "company_role",
    "company / opportunity": "company_role", "company / role": "company_role", "opportunity": "company_role",
    "status": "status",
    "link": "link", "source": "link", "url": "link",
}
# Layout assumed when a file has no recognizable header (an older log).
LEGACY_PIPELINE_LAYOUT = {1: "date", 4: "company_role", 7: "status"}


def pipeline_rows(text: str) -> list[dict]:
    """Data rows of _logs/OPPORTUNITY_PIPELINE.md as dicts keyed by field
    (date, company_role, status, link) plus "urls" (every URL in the row).
    Columns are found by the header row's names, so column order may vary."""
    layout, rows = None, []
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.split("|")]
        names = {i: PIPELINE_COLUMNS.get(c.lower()) for i, c in enumerate(cells)}
        if "date" in names.values() and "company_role" in names.values():
            layout = {i: f for i, f in names.items() if f}
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue  # separator row
        cur = layout or LEGACY_PIPELINE_LAYOUT
        row = {f: cells[i] for i, f in cur.items() if i < len(cells)}
        if not re.match(r"\d{4}-\d{2}-\d{2}", row.get("date", "")):
            continue
        row["urls"] = re.findall(r"https?://[^\s|)\]>]+", line)
        rows.append(row)
    return rows


def history_match(rec: dict, idx: dict):
    lid = rec.get("linkedin_id") or linkedin_id(rec.get("url", ""))
    if lid and lid in idx["li"]:
        return idx["li"][lid]
    for u in (rec.get("url"), rec.get("apply_url")):
        if u and norm_url(u) in idx["url"]:
            return idx["url"][norm_url(u)]
    p = pair(rec)
    if all(p) and p in idx["pair"]:
        return idx["pair"][p]
    return None


def _history_status(ref: dict) -> str:
    state = (ref.get("state") or "").lower()
    if any(w in state for w in ("submitted", "applied", "sent")):
        return "already_applied"
    return "already_seen"


# ---------------------------------------------------------------- upsert
def set_status(rec: dict, status: str, note: str = "") -> None:
    if status not in STATUSES:
        raise SystemExit(f"Unknown status {status!r}; use one of {', '.join(STATUSES)}")
    if rec.get("status") != status or note:
        rec.setdefault("history", []).append({"at": now_iso(), "status": status, "note": note})
        rec["history"] = rec["history"][-12:]
    rec["status"] = status
    if note:
        rec["status_note"] = note


def upsert(data: dict, incoming: list, source: str = "", query: str = "", idx: dict | None = None) -> dict:
    jobs = data["jobs"]
    by_pair = {}
    for k, r in jobs.items():
        by_pair.setdefault(pair(r), k)
    idx = idx if idx is not None else history_index()
    counts = {"new": 0, "merged": 0, "already_applied": 0, "already_seen": 0, "invalid": 0}
    new_keys = []
    for raw in incoming:
        rec = {k: v for k, v in raw.items() if v not in (None, "")}
        if not rec.get("title") or not rec.get("company") or not (rec.get("url") or rec.get("linkedin_id")):
            counts["invalid"] += 1
            continue
        if rec.get("linkedin_id") and not rec.get("url"):
            rec["url"] = f"https://www.linkedin.com/jobs/view/{rec['linkedin_id']}/"
        key = make_key(rec)
        src = {"source": rec.pop("source", source), "query": rec.pop("query", query), "at": now_iso()}
        existing_key = key if key in jobs else by_pair.get(pair(rec)) if all(pair(rec)) else None
        if existing_key and existing_key != key:
            old = jobs[existing_key]
            # Two requisitions on the same employer board (e.g. two countries) are different jobs.
            if (rec.get("ats_job_id") and old.get("ats_job_id") and rec.get("ats") == old.get("ats")
                    and rec.get("ats_board") == old.get("ats_board") and rec["ats_job_id"] != old["ats_job_id"]):
                existing_key = None
        if existing_key:
            old = jobs[existing_key]
            for f in FIELDS:
                if not old.get(f) and rec.get(f) not in (None, ""):
                    old[f] = rec[f]
            if key != existing_key and key not in old.setdefault("alt_keys", []):
                old["alt_keys"].append(key)
            old["last_seen"] = now_iso()
            old["sources"] = (old.get("sources", []) + [src])[-10:]
            if old.get("status") == "stale":
                set_status(old, "new", "seen again")
            counts["merged"] += 1
            continue
        rec.update({"key": key, "first_seen": now_iso(), "last_seen": now_iso(), "sources": [src]})
        hit = history_match(rec, idx)
        if hit:
            st = _history_status(hit)
            rec["history_ref"] = hit
            if hit.get("folder"):
                rec["folder"] = hit["folder"]
            set_status(rec, st, f"in {hit['where']}: {hit.get('state', '')}")
            counts[st] += 1
        else:
            set_status(rec, "new")
            counts["new"] += 1
            new_keys.append(key)
        jobs[key] = rec
        by_pair.setdefault(pair(rec), key)
    counts["new_keys"] = new_keys
    return counts


# ---------------------------------------------------------------- views
def select(data, statuses=None, bucket=None, min_score=None, limit=None):
    rows = list(data["jobs"].values())
    if statuses:
        rows = [r for r in rows if r.get("status") in statuses]
    if bucket:
        rows = [r for r in rows if (r.get("triage") or {}).get("bucket") == bucket]
    if min_score is not None:
        rows = [r for r in rows if (r.get("triage") or {}).get("score", -1) >= min_score]
    rows.sort(key=lambda r: (-(r.get("triage") or {}).get("score", -1), r.get("first_seen", "")))
    return rows[:limit] if limit else rows


def one_line(r: dict) -> str:
    t = r.get("triage") or {}
    score = t.get("score", "")
    return (f"{str(score):>3} {t.get('bucket', ''):<6} {r.get('status', ''):<15} {r['key']:<22} "
            f"{r.get('company', '')[:28]:<28} | {r.get('title', '')[:60]} | {r.get('location', '')[:30]}")


def export_md(data: dict) -> str:
    path = os.path.join(BANK_DIR, "BANK.md")
    lines = ["# Job bank", "", f"Updated {data.get('updated_at', '')}. Source of truth: `_jobbank/jobs.json`.", ""]
    groups = [("Apply next (triaged, bucket apply)", select(data, ["triaged", "queued"], "apply")),
              ("Review (triaged, bucket review)", select(data, ["triaged"], "review")),
              ("In progress", select(data, ["analyzing", "needs_you"])),
              ("Untriaged", select(data, ["new"])),
              ("Applied from the bank", select(data, ["applied"]))]
    for name, rows in groups:
        lines += [f"## {name} ({len(rows)})", ""]
        if rows:
            lines += ["| Score | Company | Title | Location | Why | Link |", "|---:|---|---|---|---|---|"]
            for r in rows[:80]:
                t = r.get("triage") or {}
                why = "; ".join((t.get("reasons") or [])[:3] + (t.get("flags") or [])[:2])
                lines.append(f"| {t.get('score', '')} | {r.get('company', '')} | {r.get('title', '')} | "
                             f"{r.get('location', '')} | {why} | [link]({r.get('url', '')}) |")
        lines.append("")
    counts = {}
    for r in data["jobs"].values():
        counts[r.get("status")] = counts.get(r.get("status"), 0) + 1
    lines += ["## Totals", "", ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())), ""]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("file"); a.add_argument("--source", default="manual")
    a.add_argument("--query", default="")
    l_ = sub.add_parser("list"); l_.add_argument("--status", default="")
    l_.add_argument("--bucket", default=""); l_.add_argument("--min-score", type=int)
    l_.add_argument("--limit", type=int, default=40); l_.add_argument("--json", action="store_true")
    s = sub.add_parser("show"); s.add_argument("key")
    st = sub.add_parser("set"); st.add_argument("key"); st.add_argument("status")
    st.add_argument("note", nargs="?", default=""); st.add_argument("--folder", default="")
    t = sub.add_parser("add-tsv", help="rows from jobhunt/browser/linkedin_cards.js")
    t.add_argument("file"); t.add_argument("--source", default="linkedin_browser")
    t.add_argument("--query", default=""); t.add_argument("--remote", action="store_true",
                                                         help="the search used the Remote filter")
    v = sub.add_parser("verdict", help="Claude's read of the posting overrides the rule score")
    v.add_argument("key"); v.add_argument("bucket", choices=("apply", "review", "skip"))
    v.add_argument("reason"); v.add_argument("--score", type=int)
    ms = sub.add_parser("mark-stale", help="open jobs not seen for N days -> stale")
    ms.add_argument("--days", type=int, default=30)
    sub.add_parser("sync-history"); sub.add_parser("export"); sub.add_parser("stats")
    args = ap.parse_args(argv)
    data = load()

    if args.cmd == "add":
        raw = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
        incoming = json.loads(raw)
        incoming = incoming if isinstance(incoming, list) else [incoming]
        counts = upsert(data, incoming, args.source, args.query)
        save(data)
        print(json.dumps(counts))
    elif args.cmd == "list":
        rows = select(data, [s for s in args.status.split(",") if s], args.bucket or None,
                      args.min_score, args.limit)
        if args.json:
            print(json.dumps([{k: r.get(k) for k in ("key", "company", "title", "location", "url",
                                                       "status", "triage", "folder")} for r in rows], indent=1))
        else:
            for r in rows:
                print(one_line(r))
            print(f"({len(rows)} shown)")
    elif args.cmd == "show":
        rec = data["jobs"].get(args.key) or next((r for r in data["jobs"].values()
                                                 if args.key in r.get("alt_keys", [])), None)
        print(json.dumps(rec, indent=1, ensure_ascii=False) if rec else f"No job {args.key}")
    elif args.cmd == "set":
        rec = data["jobs"].get(args.key)
        if not rec:
            raise SystemExit(f"No job {args.key}")
        set_status(rec, args.status, args.note)
        if args.folder:
            rec["folder"] = args.folder
        save(data)
        print(one_line(rec))
    elif args.cmd == "add-tsv":
        incoming, applied = [], []
        with open(args.file, encoding="utf-8") as fh:
            for line in fh:
                cells = line.rstrip("\n").split("\t")
                if len(cells) < 4 or not cells[0].isdigit():
                    continue
                r = {"linkedin_id": cells[0], "title": cells[1], "company": cells[2], "location": cells[3]}
                if args.remote or "remote" in cells[3].lower():
                    r.update({"remote": True, "workplace": "remote"})
                incoming.append(r)
                if len(cells) > 4 and cells[4].strip() == "1":
                    applied.append(cells[0])
        counts = upsert(data, incoming, args.source, args.query)
        for lid in applied:  # LinkedIn shows "Applied" on the card
            rec = data["jobs"].get(f"li:{lid}")
            if rec and rec.get("status") in OPEN_STATUSES:
                set_status(rec, "already_applied", "LinkedIn card says Applied")
        new_keys = counts.pop("new_keys")
        import triage as _tri
        counts["triage"] = _tri.triage(data, keys=set(new_keys))
        save(data)
        print(json.dumps(counts))
    elif args.cmd == "verdict":
        rec = data["jobs"].get(args.key)
        if not rec:
            raise SystemExit(f"No job {args.key}")
        t = rec.setdefault("triage", {})
        t.update({"bucket": args.bucket, "by": "claude", "verdict": args.reason, "at": now_iso()})
        if args.score is not None:
            t["score"] = args.score
        if rec.get("status") == "new":
            set_status(rec, "triaged")
        if args.bucket == "skip" and rec.get("status") in ("triaged", "queued"):
            set_status(rec, "skipped", args.reason)
        save(data)
        print(one_line(rec))
    elif args.cmd == "sync-history":
        idx = history_index()
        changed = 0
        for rec in data["jobs"].values():
            hit = history_match(rec, idx)
            if not hit:
                continue
            want = _history_status(hit)
            if hit.get("folder"):
                rec["folder"] = hit["folder"]
            if rec.get("status") in OPEN_STATUSES or (rec.get("status") == "already_seen" and want == "already_applied"):
                if hit.get("where") == "_applications" and (hit.get("state") == "submitted"):
                    set_status(rec, "applied", f"_applications/{hit.get('folder')} submitted")
                elif rec.get("status") not in ("queued", "analyzing", "needs_you") or want == "already_applied":
                    set_status(rec, want, f"in {hit['where']}: {hit.get('state', '')}")
                changed += 1
        save(data)
        print(f"{changed} jobs re-marked from history")
    elif args.cmd == "mark-stale":
        import datetime as _dt
        cutoff = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=args.days)).isoformat()
        n = 0
        for rec in data["jobs"].values():
            if rec.get("status") in ("new", "triaged") and rec.get("last_seen", "") < cutoff:
                set_status(rec, "stale", f"not seen for {args.days}+ days")
                n += 1
        save(data)
        print(f"{n} jobs marked stale")
    elif args.cmd == "export":
        print(export_md(data))
    elif args.cmd == "stats":
        counts, buckets = {}, {}
        for r in data["jobs"].values():
            counts[r.get("status")] = counts.get(r.get("status"), 0) + 1
            b = (r.get("triage") or {}).get("bucket")
            if b and r.get("status") == "triaged":
                buckets[b] = buckets.get(b, 0) + 1
        print(json.dumps({"total": len(data["jobs"]), "by_status": counts, "triaged_by_bucket": buckets}))


if __name__ == "__main__":
    main()
