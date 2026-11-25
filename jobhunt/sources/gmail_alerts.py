#!/usr/bin/env python3
"""Turn job-alert emails into bank records.

    python3 jobhunt/sources/gmail_alerts.py FILE [FILE ...]

FILE is a message saved from the user's mail connector (JSON with
plaintextBody) or plain text. Claude fetches the alert emails the user already
receives (the `sign_in_email` mailbox in apply_mod/config.json) with the mail
connector, saves each to a scratch file and passes the paths here. Nothing is
fetched from LinkedIn: only the email text is read.

LinkedIn alerts ("New jobs similar to ...", "<company> is hiring", "apply now
to ...") list blocks of: title / company / location / "View job: <url>".
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import bank  # noqa: E402
import triage  # noqa: E402

VIEW = re.compile(r"(?:View job|Apply now|View)[:\s]*<?(https?://\S*linkedin\.com/\S*?jobs/view/(\d+)\S*)", re.I)
BARE = re.compile(r"https?://\S*linkedin\.com/\S*?jobs/view/(\d+)")
# Header lines that are not part of a job block: alert titles and the "<First name>," greeting.
GREETING = re.compile(r"(Jobs similar to|New jobs|Your job alert|See all|Hi\b|Hello\b)|^[A-Z][\w'-]{0,30},$")


def text_of(path: str) -> str:
    raw = open(path, encoding="utf-8").read()
    try:
        d = json.loads(raw)
        return d.get("plaintextBody") or d.get("snippet") or ""
    except json.JSONDecodeError:
        return raw


def parse(text: str) -> list:
    out, seen = [], set()
    for block in re.split(r"\n-{10,}\n", text):
        m = VIEW.search(block) or BARE.search(block)
        if not m:
            continue
        jid = m.group(2) if m.re is VIEW else m.group(1)
        head = block[:m.start()]
        lines = [l.strip() for l in head.strip().splitlines() if l.strip() and "http" not in l]
        lines = [l for l in lines if not GREETING.match(l)]
        if len(lines) < 2 or jid in seen:
            continue
        seen.add(jid)
        title, company = lines[-3] if len(lines) >= 3 else lines[0], lines[-2] if len(lines) >= 3 else lines[1]
        location = lines[-1] if len(lines) >= 3 else ""
        out.append({"linkedin_id": jid, "title": title, "company": company, "location": location,
                    "remote": True if "remote" in location.lower() else None})
    return out


def main(paths):
    data = bank.load()
    total = {"new": 0, "merged": 0, "already_applied": 0, "already_seen": 0, "invalid": 0}
    keys = set()
    for p in paths:
        recs = parse(text_of(p))
        c = bank.upsert(data, recs, source="gmail_alerts", query=os.path.basename(p))
        keys |= set(c.pop("new_keys"))
        for k in total:
            total[k] += c.get(k, 0)
    total["triage"] = triage.triage(data, keys=keys)
    bank.save(data)
    print(json.dumps(total))


if __name__ == "__main__":
    main(sys.argv[1:])
