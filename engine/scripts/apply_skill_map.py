#!/usr/bin/env python3
"""Write a hand-made requirement -> skill mapping into the checklists.

Usage:
    python3 apply_mod/scripts/apply_skill_map.py map.json [more.json ...]
    python3 apply_mod/scripts/apply_skill_map.py --dry-run map.json
    python3 apply_mod/scripts/apply_skill_map.py --help

A map file is a JSON object. Keys are '<job folder name>|<requirement id>'
(for example "acme-data-engineer|R3"). A value is either
  - a skill name that exists in apply_mod/skill_taxonomy.json, or
  - 'NEW: <skill name> | <category>' to add that skill to the taxonomy
    (with no patterns) and use it.

Made by reading each requirement (better than the keyword guess in
classify_skills.py, which is only a fallback). Overwrites an existing `skill`
and `skill_category` on the mapped requirements. Unknown skill names are
reported and skipped. --dry-run prints what would change and writes nothing.

Paths are derived from this script's location (<workspace>/apply_mod/scripts/).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
TAXONOMY = ENGINE / "skill_taxonomy.json"
APPS = ENGINE.parent / "_applications"


def main() -> int:
    argv = sys.argv[1:]
    if not argv or any(a in ("-h", "--help") for a in argv):
        print(__doc__.strip())
        return 0 if argv else 2
    dry = "--dry-run" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not TAXONOMY.exists():
        print(f"ERROR: {TAXONOMY} not found.")
        return 1
    tax = json.loads(TAXONOMY.read_text(encoding="utf-8"))
    cat_of = {s["skill"]: s["category"] for s in tax.get("skills", [])}
    categories = list(tax.get("categories", []))

    mapping: dict[str, str] = {}
    for p in files:
        try:
            mapping.update(json.loads(Path(p).read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: cannot read {p}: {exc}")
            return 1

    resolved: dict[str, str] = {}
    added: list[str] = []
    for key, value in mapping.items():
        if "|" not in key:
            print(f"WARN: key {key!r} is not '<folder>|<requirement id>', skipped")
            continue
        value = str(value).strip()
        if value.upper().startswith("NEW:"):
            parts = [x.strip() for x in value[4:].split("|")]
            if len(parts) != 2 or not all(parts):
                print(f"WARN: {key}: expected 'NEW: <name> | <category>', got {value!r}; skipped")
                continue
            name, cat = parts
            if name not in cat_of:
                tax.setdefault("skills", []).append({"skill": name, "category": cat, "patterns": []})
                cat_of[name] = cat
                added.append(f"{name} ({cat})")
                if cat not in categories:
                    categories.append(cat)
            value = name
        elif value not in cat_of:
            print(f"WARN: unknown skill {value!r} for {key}; skipped (use 'NEW: <name> | <category>' to add it)")
            continue
        resolved[key] = value

    if added and not dry:
        tax["categories"] = categories
        TAXONOMY.write_text(json.dumps(tax, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if added:
        print(("Would add" if dry else "Added") + " to the taxonomy: " + ", ".join(added))

    n = 0
    seen: set[str] = set()
    jobs = sorted(d for d in APPS.iterdir() if d.is_dir()) if APPS.is_dir() else []
    for job in jobs:
        f = job / "checklist.json"
        if not f.exists():
            continue
        c = json.loads(f.read_text(encoding="utf-8"))
        changed = False
        for r in c.get("requirements", []):
            key = f"{job.name}|{r.get('id')}"
            v = resolved.get(key)
            if not v:
                continue
            seen.add(key)
            if r.get("skill") != v or r.get("skill_category") != cat_of[v]:
                print(f"{key}: {r.get('skill') or '-'} -> {v}")
                r["skill"], r["skill_category"] = v, cat_of[v]
                changed = True
                n += 1
        if changed and not dry:
            f.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for key in sorted(set(resolved) - seen):
        print(f"WARN: {key} not found in any checklist")
    print(("Would update" if dry else "Updated") + f" {n} requirement(s) from {len(resolved)} mapped key(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
