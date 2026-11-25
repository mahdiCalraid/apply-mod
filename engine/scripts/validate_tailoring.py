#!/usr/bin/env python3
"""Check a job's tailored resume and cover letter against SPEC §3.

    python3 apply_mod/scripts/validate_tailoring.py _applications/<folder>
    python3 apply_mod/scripts/validate_tailoring.py --help

Reads apply_mod/config.json. Required (no default; a missing one is an error
that points to apply_mod/SETUP.md): file_prefix, email, and one of
resume_name / preferred_name / full_name. Defaults: legacy_emails [],
documents.letter_words [250, 400].

Errors (exit 1):
- missing files: checklist.json, tailoring.json, <file_prefix>_Resume.md,
  <file_prefix>_Cover_Letter.md
- the resume header doesn't use the resume_name (or preferred_name) and the
  email from config.json, or any legacy email from config.json appears
- a tailoring.json bullet is not in the resume, has no source, cites a claim
  id that doesn't exist, or cites a requirement id that doesn't exist
- a bullet is mapped to a requirement whose status is "missing" (rule 3)

Warnings (printed, exit 0): a "missing" requirement's name appears verbatim in
the resume; a "missing" requirement has a user note but the cover letter
shares no significant word with the requirement or its skill (a heuristic:
wording varies); a "have"/"partial" requirement has no resume
bullet mapped to it; the cover letter is outside the documents.letter_words
range.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_checklist import load_claim_ids, load_config, load_fact_ids, normalize  # noqa: E402

SOURCES = {"resume", "claim", "linkedin", "user"}
DEFAULT_LETTER_WORDS = (250, 400)
REQUIRED_KEYS = ("file_prefix", "email", ("resume_name", "preferred_name", "full_name"))
STOPWORDS = {
    "with", "and", "the", "for", "from", "into", "that", "this", "years", "year", "experience",
    "knowledge", "skills", "skill", "ability", "strong", "plus", "using", "work", "working",
    "have", "some", "other", "related", "preferred", "required", "least", "more", "than",
    "such", "similar", "any", "are", "our", "you", "your", "etc", "one", "two", "use", "own",
}


def significant_words(text: str) -> set[str]:
    words = {w.strip(".,;:()[]/'\"") for w in normalize(text or "").split()}
    return {w for w in words if len(w) >= 3 and w not in STOPWORDS}


def letter_word_range(cfg: dict) -> tuple[int, int]:
    words = (cfg.get("documents") or {}).get("letter_words")
    if isinstance(words, (list, tuple)) and len(words) == 2 and all(isinstance(w, int) for w in words):
        return min(words), max(words)
    return DEFAULT_LETTER_WORDS


def validate(folder: Path) -> tuple[list[str], list[str]]:
    cfg = load_config(REQUIRED_KEYS)
    prefix = str(cfg.get("file_prefix") or "").strip()
    name = str(cfg.get("resume_name") or cfg.get("preferred_name") or cfg.get("full_name") or "").strip()
    email = str(cfg.get("email") or "").strip()
    legacy_emails = [e for e in (cfg.get("legacy_emails") or []) if isinstance(e, str) and e.strip()]
    errors: list[str] = []
    warnings: list[str] = []

    paths = {
        "checklist": folder / "checklist.json",
        "tailoring": folder / "tailoring.json",
        "resume": folder / f"{prefix}_Resume.md",
        "letter": folder / f"{prefix}_Cover_Letter.md",
    }
    for key, path in paths.items():
        if not path.exists():
            errors.append(f"missing {path.name}")
    if errors:
        return errors, warnings

    checklist = json.loads(paths["checklist"].read_text(encoding="utf-8"))
    try:
        tailoring = json.loads(paths["tailoring"].read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"tailoring.json is not valid JSON: {e}"], warnings
    resume = paths["resume"].read_text(encoding="utf-8")
    letter = paths["letter"].read_text(encoding="utf-8")
    resume_n = normalize(resume)
    letter_n = normalize(letter)

    head = resume[:600]
    if name and name.lower() not in head.lower():
        errors.append(f'resume header must use the name "{name}" (resume_name, else preferred_name, from apply_mod/config.json)')
    if email and email.lower() not in head.lower():
        errors.append(f"resume header must show {email}")
    for legacy in legacy_emails:
        if legacy.lower() in resume.lower() or legacy.lower() in letter.lower():
            errors.append(f"legacy email {legacy} must not appear")

    reqs = {r["id"]: r for r in checklist.get("requirements", [])}
    claim_ids = load_claim_ids()
    fact_ids = load_fact_ids()

    if tailoring.get("schema") != "apply-tailoring/1":
        errors.append('tailoring.json schema must be "apply-tailoring/1"')
    bullets = tailoring.get("bullets")
    if not isinstance(bullets, list) or not bullets:
        errors.append("tailoring.json needs a non-empty bullets list")
        bullets = []

    covered: set[str] = set()
    for i, b in enumerate(bullets, 1):
        where = f"bullets[{i}]"
        text = b.get("text", "")
        if not text:
            errors.append(f"{where}: empty text")
            continue
        if normalize(text) not in resume_n:
            errors.append(f"{where}: text not found in the resume: {text[:70]}…")
        srcs = b.get("sources") or []
        if not srcs:
            errors.append(f"{where}: no sources (every line must trace to evidence)")
        for s in srcs:
            if s.get("source") not in SOURCES:
                errors.append(f"{where}: source must be one of {sorted(SOURCES)}")
            if s.get("source") == "claim" and s.get("ref") not in claim_ids:
                errors.append(f"{where}: claim {s.get('ref')} is not in the claim catalog")
            if s.get("source") == "user" and s.get("ref") not in fact_ids:
                errors.append(f"{where}: user fact {s.get('ref')} is not in _profile/user_facts.json")
        for rid in b.get("requirement_ids") or []:
            r = reqs.get(rid)
            if r is None:
                errors.append(f"{where}: requirement {rid} not in checklist.json")
            elif r.get("status") == "missing":
                errors.append(
                    f"{where}: mapped to {rid} ({r['requirement']}), which is ❌ missing — "
                    "missing requirements stay out of the resume"
                )
            else:
                covered.add(rid)

    for rid, r in reqs.items():
        name_n = normalize(r.get("requirement", ""))
        if r.get("status") == "missing":
            if name_n and name_n in resume_n:
                warnings.append(f"{rid} is missing but its name appears in the resume: {r['requirement']}")
            note = (r.get("note") or "").strip()
            if note:
                topic = significant_words(r.get("requirement", "")) | significant_words(r.get("skill", ""))
                topic = topic or significant_words(note)
                letter_words = set(letter_n.split())
                if topic and not any(w in letter_words for w in topic):
                    warnings.append(f"{rid} is missing and has your note, but the cover letter doesn't seem "
                                    f"to mention it: {r['requirement']}")
        elif r.get("category") != "logistics" and rid not in covered:
            warnings.append(f"{rid} ({r['status']}) has no resume bullet mapped to it: {r['requirement']}")

    lo, hi = letter_word_range(cfg)
    n_words = len(letter_n.split())
    if not lo <= n_words <= hi:
        warnings.append(f"cover letter is about {n_words} words; documents.letter_words is {lo}-{hi}")

    return errors, warnings


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    folder = Path(sys.argv[1]).resolve()
    errors, warnings = validate(folder)
    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"ERROR: {e}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
