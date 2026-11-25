#!/usr/bin/env python3
"""Copy the user's checklist edits into _profile/user_facts.json (add-only).

Usage: python3 apply_mod/scripts/sync_user_facts.py [job folder ...]
       python3 apply_mod/scripts/sync_user_facts.py --help
Paths are derived from this script's location (<workspace>/apply_mod/scripts/).
With no folders, syncs every _applications/*/checklist.json.

The Apply pane does the same on every edit; this script is for backfills and
for Claude after it rewrites a checklist. A fact is a row where the user changed
the status, wrote a note, or edited Claude's wording. Facts are matched by job
and posting quote, keep their U### id, and are never deleted here (the pane
removes one when the user puts a row back to Claude's answer).
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPS = ROOT / "_applications"
FACTS = ROOT / "_profile" / "user_facts.json"
ABOUT = ("Written by the Apply pane from your checklist edits; read by ANALYZE, TAILOR and APPLY. "
         "See apply_mod/USER_FACTS.md.")
KEYS = ("job", "company", "title", "requirement_id", "requirement", "quote", "category",
        "weight", "ai_status", "status", "note", "wording")


def quote_key(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def user_change(r: dict) -> dict | None:
    note = (r.get("note") or "").strip()
    edited = "ai_proposed_wording" in r and \
        (r.get("proposed_wording") or "").strip() != (r.get("ai_proposed_wording") or "").strip()
    if not note and not edited and r.get("status") == r.get("ai_status"):
        return None
    return {"note": note, "wording": ((r.get("proposed_wording") or "").strip() or None) if edited else None}


def load() -> dict:
    if FACTS.exists():
        data = json.loads(FACTS.read_text(encoding="utf-8"))
        if isinstance(data.get("facts"), list):
            return data
    return {"schema": "apply-user-facts/1", "about": ABOUT, "facts": []}


def sync(folders: list[Path]) -> tuple[int, int]:
    data = load()
    facts = data["facts"]
    next_num = max([int(f["id"][1:]) for f in facts if f.get("id", "U")[1:].isdigit()] or [0]) + 1
    added = updated = 0
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for folder in folders:
        path = folder / "checklist.json"
        if not path.exists():
            continue
        c = json.loads(path.read_text(encoding="utf-8"))
        job = c.get("job", {})
        for r in c.get("requirements", []):
            change = user_change(r)
            if not change:
                continue
            body = {
                "job": job.get("id"), "company": job.get("company"), "title": job.get("title"),
                "requirement_id": r.get("id"), "requirement": r.get("requirement"),
                "quote": r.get("quote"), "category": r.get("category"), "weight": r.get("weight"),
                "ai_status": r.get("ai_status"), "status": r.get("status"), **change,
            }
            old = next((f for f in facts if f.get("job") == body["job"]
                        and quote_key(f.get("quote")) == quote_key(body["quote"])), None)
            if old and all(old.get(k) == body[k] for k in KEYS):
                continue
            if old:
                old.update(body, updated_at=now)
                updated += 1
            else:
                facts.append({"id": f"U{next_num:03d}", **body, "updated_at": now})
                next_num += 1
                added += 1
    if added or updated:
        facts.sort(key=lambda f: f["id"])
        data["about"] = ABOUT
        FACTS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return added, updated


def load_fact_ids() -> set[str]:
    if not FACTS.exists():
        return set()
    return {f.get("id") for f in json.loads(FACTS.read_text(encoding="utf-8")).get("facts", [])}


def main() -> int:
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__.strip())
        return 0
    args = [Path(a) if Path(a).is_absolute() else (Path.cwd() / a).resolve() for a in sys.argv[1:]]
    folders = args or (sorted(p for p in APPS.iterdir() if p.is_dir()) if APPS.is_dir() else [])
    added, updated = sync(folders)
    print(f"OK: {added} added, {updated} updated -> {FACTS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
