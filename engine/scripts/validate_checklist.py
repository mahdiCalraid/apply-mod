#!/usr/bin/env python3
"""Validate an Apply-mod checklist.json against its posting.md and the claim catalog.

Usage: python3 apply_mod/scripts/validate_checklist.py <job folder>
       python3 apply_mod/scripts/validate_checklist.py --help
Paths are derived from this script's location (<workspace>/apply_mod/scripts/).
Prints OK and exits 0, or prints one error per line and exits 1.

"AI extracts, code checks": every quote must really be in the posting, every
cited claim must exist, and the tailoring rules' shape (SPEC §3) must hold.
Every requirement needs a non-empty `reasoning` (error). `skill` and
`skill_category` (canonical names from apply_mod/skill_taxonomy.json) are
checked when present; if missing it is a warning (WARN lines, exit 0), since
apply_mod/scripts/classify_skills.py fills them.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "_profile" / "professional_evidence" / "claim_catalog.json"
USER_FACTS = ROOT / "_profile" / "user_facts.json"

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

STATUSES = {"have", "partial", "missing"}
WEIGHTS = {"required", "preferred"}
CATEGORIES = {"skill", "tool", "experience", "education", "domain", "soft", "logistics"}
BLOCKER_TYPES = {"clearance", "citizenship", "onsite", "defense", "religious", "other"}
EVIDENCE_SOURCES = {"resume", "claim", "linkedin", "user"}
JOB_KEYS = ("id", "company", "title", "url")


def load_config(required: tuple = ()) -> dict:
    """Read apply_mod/config.json or exit with a pointer to SETUP.md.

    `required` names the identity keys the calling script needs (CONFIG.md:
    they have no default). Each entry is a key, or a tuple of keys of which
    at least one must be non-empty. A missing one exits with an error that
    points to SETUP.md."""
    if not CONFIG_PATH.exists():
        print(f"ERROR: {CONFIG_PATH} not found. The workspace is not set up yet; "
              "follow apply_mod/SETUP.md to create apply_mod/config.json.")
        sys.exit(1)
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: {CONFIG_PATH} is not valid JSON: {exc}. See apply_mod/SETUP.md.")
        sys.exit(1)
    if not isinstance(cfg, dict):
        print(f"ERROR: {CONFIG_PATH} must be a JSON object. See apply_mod/SETUP.md.")
        sys.exit(1)
    missing = []
    for entry in required:
        keys = entry if isinstance(entry, tuple) else (entry,)
        if not any(str(cfg.get(k) or "").strip() for k in keys):
            missing.append(" or ".join(keys))
    if missing:
        print(f"ERROR: {', '.join(missing)} missing in {CONFIG_PATH} (no default; "
              "follow apply_mod/SETUP.md to fill it).")
        sys.exit(1)
    return cfg


def normalize(text: str) -> str:
    # Case-, whitespace- and punctuation-variant-insensitive comparison.
    text = text.lower()
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"')
    text = text.replace("–", "-").replace("—", "-")
    text = re.sub(r"[*_`#>]", " ", text)  # markdown emphasis/bullets
    text = re.sub(r"^\s*[-•·]\s*", " ", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def load_claim_ids() -> set[str]:
    if not CATALOG.exists():
        return set()
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    return {c.get("claim_id") for c in data.get("claims", []) if c.get("claim_id")}


def load_fact_ids() -> set[str]:
    """Ids of the user's own answers (U###), written by the Apply pane."""
    if not USER_FACTS.exists():
        return set()
    data = json.loads(USER_FACTS.read_text(encoding="utf-8"))
    return {f.get("id") for f in data.get("facts", []) if f.get("id")}


def load_taxonomy_skills() -> dict[str, str]:
    """skill -> category from apply_mod/skill_taxonomy.json (empty if absent)."""
    path = Path(__file__).resolve().parent.parent / "skill_taxonomy.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {s.get("skill"): s.get("category") for s in data.get("skills", []) if s.get("skill")}


def validate(folder: Path, warnings: list[str] | None = None) -> list[str]:
    errors: list[str] = []
    if warnings is None:
        warnings = []
    taxonomy = load_taxonomy_skills()
    checklist_path = folder / "checklist.json"
    posting_path = folder / "posting.md"
    if not checklist_path.exists():
        return [f"missing {checklist_path}"]
    if not posting_path.exists():
        return [f"missing {posting_path}"]

    try:
        data = json.loads(checklist_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"checklist.json is not valid JSON: {exc}"]

    posting = normalize(posting_path.read_text(encoding="utf-8"))
    claim_ids = load_claim_ids()
    fact_ids = load_fact_ids()

    def check_quote(where: str, quote: object) -> None:
        if not isinstance(quote, str) or not quote.strip():
            errors.append(f"{where}: quote is empty")
        elif normalize(quote) not in posting:
            errors.append(f"{where}: quote not found in posting.md: {quote[:80]!r}")

    if data.get("schema") != "apply-checklist/1":
        errors.append("schema must be 'apply-checklist/1'")

    job = data.get("job")
    if not isinstance(job, dict):
        errors.append("job must be an object")
    else:
        for key in JOB_KEYS:
            if not isinstance(job.get(key), str) or not job[key].strip():
                errors.append(f"job.{key} is required")
        if job.get("id") and job["id"] != folder.name:
            errors.append(f"job.id {job['id']!r} must equal the folder name {folder.name!r}")

    if not isinstance(data.get("summary"), str) or not data["summary"].strip():
        errors.append("summary is required")

    for i, blocker in enumerate(data.get("blockers") or []):
        where = f"blockers[{i}]"
        if blocker.get("type") not in BLOCKER_TYPES:
            errors.append(f"{where}: type must be one of {sorted(BLOCKER_TYPES)}")
        check_quote(where, blocker.get("quote"))

    reqs = data.get("requirements")
    if not isinstance(reqs, list) or not reqs:
        errors.append("requirements must be a non-empty list")
        reqs = []

    seen: set[str] = set()
    for i, req in enumerate(reqs):
        rid = req.get("id") or f"#{i}"
        where = f"requirement {rid}"
        if rid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(rid)
        if not isinstance(req.get("requirement"), str) or not req["requirement"].strip():
            errors.append(f"{where}: requirement text is required")
        check_quote(where, req.get("quote"))
        if req.get("weight") not in WEIGHTS:
            errors.append(f"{where}: weight must be required|preferred")
        if req.get("category") not in CATEGORIES:
            errors.append(f"{where}: category must be one of {sorted(CATEGORIES)}")
        for key in ("ai_status", "status"):
            if req.get(key) not in STATUSES:
                errors.append(f"{where}: {key} must be have|partial|missing")

        evidence = req.get("evidence") or []
        for j, item in enumerate(evidence):
            if item.get("source") not in EVIDENCE_SOURCES:
                errors.append(f"{where}: evidence[{j}].source must be resume|claim|linkedin|user")
            if item.get("source") == "claim" and claim_ids and item.get("ref") not in claim_ids:
                errors.append(f"{where}: evidence[{j}] cites unknown claim {item.get('ref')!r}")
            if item.get("source") == "user" and item.get("ref") not in fact_ids:
                errors.append(f"{where}: evidence[{j}] cites unknown user fact {item.get('ref')!r}")

        # The user's status wins. A row the user re-rated in the pane may lack
        # evidence/wording until tailoring fills it, or keep stale wording.
        status = req.get("status") or req.get("ai_status")
        user_changed = req.get("status") != req.get("ai_status")
        wording = req.get("proposed_wording")
        if user_changed:
            pass
        elif status in ("have", "partial"):
            if not evidence:
                errors.append(f"{where}: {status} needs at least one evidence item")
            if not isinstance(wording, str) or not wording.strip():
                errors.append(f"{where}: {status} needs proposed_wording")
        elif status == "missing" and wording not in (None, ""):
            errors.append(f"{where}: missing must have proposed_wording null (not in the resume)")

        if not isinstance(req.get("note", ""), str):
            errors.append(f"{where}: note must be a string")

        # The Skills view shows `reasoning` as the answer to "why this status".
        if not isinstance(req.get("reasoning"), str) or not req["reasoning"].strip():
            errors.append(f"{where}: reasoning is required (have = what evidence covers it, "
                          "partial = why only partly, missing = what was searched and not found)")
        skill = (req.get("skill") or "").strip() if isinstance(req.get("skill"), str) else ""
        skill_cat = (req.get("skill_category") or "").strip() if isinstance(req.get("skill_category"), str) else ""
        if not skill or not skill_cat:
            warnings.append(f"{where}: no skill/skill_category yet (run python3 apply_mod/scripts/classify_skills.py "
                            f"_applications/{folder.name})")
        elif taxonomy and skill != "Other requirements" and skill not in taxonomy:
            warnings.append(f"{where}: skill {skill!r} is not in apply_mod/skill_taxonomy.json")

    return errors


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[2])
        return 2
    folder = Path(sys.argv[1])
    if not folder.is_absolute():
        folder = (Path.cwd() / folder).resolve()
    warnings: list[str] = []
    errors = validate(folder, warnings)
    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for err in errors:
            print(err)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
