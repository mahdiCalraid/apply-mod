#!/usr/bin/env python3
"""Add `skill` and `skill_category` to every requirement in the checklists.

Usage:
    python3 apply_mod/scripts/classify_skills.py                 # all jobs, write
    python3 apply_mod/scripts/classify_skills.py --check         # all jobs, report only
    python3 apply_mod/scripts/classify_skills.py _applications/<folder> [...]
    python3 apply_mod/scripts/classify_skills.py --help

The canonical names come from apply_mod/skill_taxonomy.json: each entry's
`patterns` (case-insensitive regular expressions) are tried on the requirement
text, then on the posting quote; the first matching entry wins. An entry with
`only` applies only to requirements whose checklist `category` is listed.

A requirement that already has a `skill` (written by the analyzer or by
apply_skill_map.py) keeps it. Requirements nothing matches get
"Other requirements"; the script lists them so the taxonomy can grow (edit
skill_taxonomy.json, or map them by hand with apply_skill_map.py).

Paths are derived from this script's location (<workspace>/apply_mod/scripts/).
No third-party packages.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
WORKSPACE = ENGINE.parent
TAXONOMY = ENGINE / "skill_taxonomy.json"
APPS = WORKSPACE / "_applications"
OTHER = ("Other requirements", "Other requirements")


def load_taxonomy(path: Path = TAXONOMY) -> list[tuple[str, str, list[re.Pattern], set[str]]]:
    if not path.exists():
        print(f"ERROR: {path} not found (it ships with the engine; copy it back from the plugin).")
        sys.exit(1)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: {path} is not valid JSON: {exc}")
        sys.exit(1)
    entries = []
    for e in data.get("skills", []):
        pats = []
        for p in e.get("patterns", []):
            try:
                pats.append(re.compile(p, re.I))
            except re.error as exc:
                print(f"WARN: bad pattern {p!r} in {e.get('skill')!r}: {exc}")
        entries.append((e["skill"], e["category"], pats, set(e.get("only") or [])))
    return entries


def classify(req: dict, entries) -> tuple[str, str]:
    cat = req.get("category", "")
    for text in (req.get("requirement", ""), req.get("quote", "")):
        for skill, category, pats, only in entries:
            if only and cat not in only:
                continue
            if any(p.search(text or "") for p in pats):
                return skill, category
    return OTHER


def run(folders: list[Path], write: bool) -> int:
    entries = load_taxonomy()
    counts: Counter = Counter()
    other: list[str] = []
    changed_files = 0
    for f in folders:
        p = f / "checklist.json"
        if not p.exists():
            continue
        try:
            c = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"WARN: {p} is not valid JSON, skipped: {exc}")
            continue
        changed = False
        for r in c.get("requirements", []):
            if (r.get("skill") or "").strip():
                counts[r["skill"]] += 1
                if not (r.get("skill_category") or "").strip():
                    r["skill_category"] = next((cat for s, cat, _, _ in entries if s == r["skill"]), OTHER[1])
                    changed = True
                continue
            skill, cat = classify(r, entries)
            r["skill"], r["skill_category"] = skill, cat
            counts[skill] += 1
            changed = True
            if skill == OTHER[0]:
                other.append(f"{f.name}|{r.get('id', '?')}: {r.get('requirement', '')[:90]}")
        if changed and write:
            p.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            changed_files += 1
    for k, v in counts.most_common():
        print(f"{v:4d}  {k}")
    if other:
        print(f"\n{len(other)} requirement(s) fell through to {OTHER[0]!r}:")
        print("\n".join(other[:40]))
    print(f"\nUpdated {changed_files} checklist file(s)." if write else "\nReport only (--check): nothing written.")
    return 0


def main() -> int:
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__.strip())
        return 0
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        folders = [Path(a).resolve() for a in args]
    elif APPS.is_dir():
        folders = sorted(d for d in APPS.iterdir() if d.is_dir())
    else:
        print(f"No {APPS} folder (is the workspace set up? see apply_mod/SETUP.md)")
        return 1
    return run(folders, write="--check" not in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
