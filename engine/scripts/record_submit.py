#!/usr/bin/env python3
"""Record a confirmed submission everywhere it belongs (APPLY.md section 6).

Usage:
    python3 apply_mod/scripts/record_submit.py <id> --confirm "text shown" --confirm-url URL \\
        [--note "portal, uploads, any human step"] [--bank-key KEY]
    python3 apply_mod/scripts/record_submit.py --help

<id> is the job folder name under _applications/ (a path to the folder also works).
Run it only on visible proof of submission (a confirmation page or email).

It:
  1. writes receipt.md in the job folder (time, apply_url, confirmation text and
     URL, the uploaded files <file_prefix>_*.pdf, the note);
  2. sets state.json to "submitted" (clears needs and items, appends history);
  3. adds or updates the job's row in _logs/OPPORTUNITY_PIPELINE.md
     (Date | Company — Role | Location | Status | Next action | Follow-up | Link | Notes),
     status "submitted", follow-up date workflow.follow_up_days after today
     (apply_mod/config.json, default 10); the file is created from
     apply_mod/templates/OPPORTUNITY_PIPELINE.template.md if it is missing;
  4. only if the optional job bank exists (_jobbank/ and jobhunt/bank.py in the
     workspace) and --bank-key is given: marks that job "applied" in the bank.

Paths are derived from this script's location (<workspace>/apply_mod/scripts/).
No third-party packages.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
WORKSPACE = ENGINE.parent
CONFIG_PATH = ENGINE / "config.json"
APPS = WORKSPACE / "_applications"
PIPELINE = WORKSPACE / "_logs" / "OPPORTUNITY_PIPELINE.md"
PIPELINE_TEMPLATE = ENGINE / "templates" / "OPPORTUNITY_PIPELINE.template.md"
COLUMNS = ["Date", "Company — Role", "Location", "Status", "Next action", "Follow-up", "Link", "Notes"]
# Older pipeline headers map onto the same values.
ALIASES = {"company / opportunity": "company — role", "source": "link", "notes / blockers": "notes"}
DEFAULT_FOLLOW_UP_DAYS = 10


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        sys.exit(f"ERROR: {CONFIG_PATH} not found. Follow apply_mod/SETUP.md to create it.")
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(f"ERROR: {CONFIG_PATH} is not valid JSON: {exc}. See apply_mod/SETUP.md.")
    if not str(cfg.get("file_prefix") or "").strip():
        sys.exit(f"ERROR: file_prefix is missing in {CONFIG_PATH}. See apply_mod/SETUP.md.")
    return cfg


def cell(value) -> str:
    text = " ".join(str(value if value not in (None, "") else "—").split())
    return text.replace("|", "/")


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def update_pipeline(values: dict[str, str], key: str) -> str:
    """Add or update the row whose Company — Role cell equals `key`. Returns 'added' or 'updated'."""
    if not PIPELINE.exists():
        PIPELINE.parent.mkdir(parents=True, exist_ok=True)
        if PIPELINE_TEMPLATE.exists():
            PIPELINE.write_text(PIPELINE_TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            PIPELINE.write_text("# Opportunity Pipeline\n\n| " + " | ".join(COLUMNS) + " |\n|"
                                + "---|" * len(COLUMNS) + "\n", encoding="utf-8")
    lines = PIPELINE.read_text(encoding="utf-8").splitlines()
    header_i = next((i for i, l in enumerate(lines)
                     if l.strip().startswith("|") and split_row(l)[0].lower() == "date"), None)
    if header_i is None:
        lines += ["", "| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
        header_i = len(lines) - 2
    header = [h.lower() for h in split_row(lines[header_i])]
    header = [ALIASES.get(h, h) for h in header]
    end = header_i + 2  # first line after the separator
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    role_col = header.index("company — role") if "company — role" in header else None

    def render(existing: list[str] | None) -> str:
        cells = []
        for j, h in enumerate(header):
            old = existing[j] if existing and j < len(existing) else ""
            if h == "date" and existing:
                cells.append(old or values["date"])  # keep the date the row was first added
            elif h == "notes" and existing and old not in ("", "—") and values["notes"] not in old:
                cells.append(f"{old}; {values['notes']}")
            elif h in values:
                cells.append(values[h])
            else:
                cells.append(old or "—")
        return "| " + " | ".join(cell(c) for c in cells) + " |"

    for i in range(header_i + 2, end):
        row = split_row(lines[i])
        if role_col is not None and role_col < len(row) and row[role_col].lower() == key.lower():
            lines[i] = render(row)
            PIPELINE.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return "updated"
    lines.insert(end, render(None))
    PIPELINE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "added"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage=argparse.SUPPRESS)
    ap.add_argument("folder", help="job folder name under _applications/ (or a path to it)")
    ap.add_argument("--confirm", required=True, help="the confirmation text exactly as shown")
    ap.add_argument("--confirm-url", required=True, help="the confirmation page URL (or where the email was seen)")
    ap.add_argument("--note", default="", help="one line: portal, uploads, any human step")
    ap.add_argument("--bank-key", default="", help="job bank key (only used when _jobbank/ exists)")
    a = ap.parse_args()

    cfg = load_config()
    prefix = str(cfg["file_prefix"]).strip()
    try:
        days = int((cfg.get("workflow") or {}).get("follow_up_days", DEFAULT_FOLLOW_UP_DAYS))
    except (TypeError, ValueError):
        days = DEFAULT_FOLLOW_UP_DAYS

    f = Path(a.folder)
    if not f.is_dir():
        f = APPS / a.folder
    f = f.resolve()
    if not (f / "checklist.json").exists() or not (f / "state.json").exists():
        print(f"ERROR: {f} needs checklist.json and state.json")
        return 1
    job = json.loads((f / "checklist.json").read_text(encoding="utf-8")).get("job", {})
    st_path = f / "state.json"
    st = json.loads(st_path.read_text(encoding="utf-8"))

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    today = dt.date.today()
    company, title = job.get("company", "?"), job.get("title", "?")
    files = sorted(p.name for p in f.glob(f"{prefix}_*.pdf"))

    receipt = (f"# Receipt: {company} — {title}\n\n"
               f"- Submitted: {now.isoformat()}\n"
               f"- Apply URL: {st.get('apply_url') or job.get('url') or '—'}\n"
               f"- Confirmation shown: \"{a.confirm}\"\n"
               f"- Confirmation URL: {a.confirm_url}\n"
               f"- Files uploaded: {', '.join(files) or 'none found'}\n"
               f"- Notes: {a.note or '—'}\n")
    (f / "receipt.md").write_text(receipt, encoding="utf-8")

    st.update(state="submitted", needs=None, items=[], updated_at=now.isoformat())
    st.setdefault("history", []).append(
        {"at": now.isoformat(), "state": "submitted", "note": (a.note or a.confirm)[:160]})
    st_path.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    key = f"{company} — {title}"
    how = update_pipeline({
        "date": str(today),
        "company — role": key,
        "location": job.get("location") or "—",
        "status": "submitted",
        "next action": "Wait for response",
        "follow-up": str(today + dt.timedelta(days=days)),
        "link": a.confirm_url,
        "notes": f"Submitted {today}" + (f": {a.note}" if a.note else ""),
    }, key)

    bank = WORKSPACE / "jobhunt" / "bank.py"
    if a.bank_key:
        if (WORKSPACE / "_jobbank").is_dir() and bank.exists():
            r = subprocess.run([sys.executable, str(bank), "set", a.bank_key, "applied", a.confirm[:100],
                                "--folder", f.name], check=False)
            if r.returncode != 0:
                print(f"WARN: job bank update failed (exit {r.returncode}); the rest is recorded")
        else:
            print("Note: no job bank in this workspace (_jobbank/ or jobhunt/bank.py missing); --bank-key ignored")

    print(f"Recorded {f.name}: submitted (receipt.md written, pipeline row {how}, "
          f"follow-up {today + dt.timedelta(days=days)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
