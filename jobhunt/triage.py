#!/usr/bin/env python3
"""Rule-based pre-score for jobs in the bank (status 'new' -> 'triaged').

    python3 jobhunt/triage.py            # triage every 'new' job
    python3 jobhunt/triage.py --all      # re-score open jobs too (after editing scoring.json)
    python3 jobhunt/triage.py --explain KEY

Score = best title family + bonuses (e.g. preferred industries) + keyword
hits + location fit + seniority + recency - penalties. Every weight and
pattern comes from the user's jobhunt/config/scoring.json; the local area
falls back to apply_mod/config.json (home_base, nearby_places). Blockers with
action "skip" (and jobs outside the location scope or over a company cap)
force bucket 'skip'; blockers with action "review" cap a job at 'review'.
This is a sieve, not a verdict: TRIAGE.md has Claude read the posting.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bank  # noqa: E402
from common import apply_config, config, norm_company, now_iso  # noqa: E402


def _rx(p):
    return re.compile(p, re.I) if p else None


def _words_rx(items):
    items = [i.strip().lower() for i in items or [] if i and i.strip()]
    if not items:
        return None
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(i) for i in items) + r")(?![a-z0-9])", re.I)


def _city(value: str) -> str:
    return (value or "").split(",")[0].strip()


def company_matches(cap_company: str, company: str) -> bool:
    a, b = norm_company(cap_company), norm_company(company)
    return bool(a and b) and (a == b or b.startswith(a + " ") or a.startswith(b + " "))


class Scorer:
    def __init__(self, cfg: dict | None = None, caps: dict | None = None, apply_cfg: dict | None = None,
                 apps: list | None = None):
        c = cfg if cfg is not None else config("scoring.json", required=True)
        self.c = c
        self.families = [(f["name"], int(f["points"]), _rx(f["pattern"])) for f in c.get("families", [])]
        self.bonuses = [(b["name"], int(b["points"]), _rx(b["pattern"])) for b in c.get("bonuses", [])]
        kw = c.get("keywords") or {}
        self.kw = (kw.get("label", "keywords"), int(kw.get("points", 0)), _rx(kw.get("pattern", "")))
        sen = c.get("seniority") or {}
        self.senior = (int(sen.get("points", 0)), _rx(sen.get("pattern", "")))
        self.blockers = [(b["name"], _rx(b["pattern"]), b.get("action", "review")) for b in c.get("blockers", [])]

        loc = c.get("location") or {}
        self.loc_points = int(loc.get("points", 15))
        ac = apply_cfg if apply_cfg is not None else apply_config()
        places = list(loc.get("local_places") or [])
        if not places:  # fall back to the Apply mod's own location scope
            places = [_city(ac.get("home_base", "")), _city(ac.get("city_state", ""))] + \
                list(ac.get("nearby_places") or [])
        self.local = _words_rx(places)
        self.local_region = _rx("|".join(loc.get("local_region_patterns") or []))
        # True / False from the user's remote_scope; missing (None) = unknown: remote jobs go to review.
        self.remote_ok = loc.get("remote_ok")
        self.remote_ok_markers = _words_rx(loc.get("remote_ok_markers"))
        self.remote_excluded = _words_rx(loc.get("remote_excluded_markers"))
        self.nationwide = _words_rx(loc.get("nationwide_markers"))

        self.caps = caps if caps is not None else (config("caps.json", {}) or {})
        self.apps = apps if apps is not None else bank.applications()

    # -------------------------------------------------------------- caps
    def cap_block(self, company: str):
        if not company:
            return None
        today = dt.date.today()
        rule = next((cp for cp in self.caps.get("companies", []) or []
                     if company_matches(cp.get("company", ""), company)), None)
        if rule is None:
            rule = self.caps.get("per_company") or {}
        mx, days = rule.get("max"), rule.get("window_days") or 30
        if not mx:
            return None
        n = 0
        for a in self.apps:
            if a.get("state") != "submitted" or not company_matches(company, a.get("company", "")):
                continue
            try:
                age = (today - dt.date.fromisoformat(a.get("submitted") or "")).days
            except ValueError:
                age = 0
            if age <= days:
                n += 1
        return f"company cap: {n}/{mx} applications in {days} days" if n >= mx else None

    # -------------------------------------------------------------- location
    def location(self, r):
        raw = r.get("location") or ""
        loc = raw.lower()
        text = f"{loc} {(r.get('title') or '').lower()} {(r.get('workplace') or '').lower()}"
        remote = r.get("remote") is True or "remote" in text
        if self.local and self.local.search(loc):
            return "local", "local area"
        if self.local_region and self.local_region.search(loc) and not remote:
            return "local", f"home region (check the city: {raw})"
        if remote:
            if self.remote_ok is None:
                return "remote?", (f"remote job, but location.remote_ok is not set in jobhunt/config/scoring.json "
                                   f"(see jobhunt/SETUP_JOBHUNT.md); check it against remote_scope ({raw})")
            if not self.remote_ok:
                return "out", f"remote job; the location scope is local only ({raw})"
            ok = bool(self.remote_ok_markers and self.remote_ok_markers.search(loc))
            if self.remote_excluded and self.remote_excluded.search(loc) and not ok:
                return "out", f"remote outside the remote scope ({raw})"
            if loc and "remote" not in loc and not ok:
                return "remote?", f"marked remote but the location says '{raw}'"
            return "remote", "remote in scope"
        if not loc or re.fullmatch(r"\s*\d+ locations\s*", loc) or "virtual" in loc:
            return "unknown", f"location unclear ({raw or 'not stated'}); check the posting"
        if self.nationwide and self.nationwide.fullmatch(re.sub(r"\s*\(.*\)\s*$", "", loc).strip()):
            return "remote?", f"nationwide listing ({raw}); confirm it is remote"
        return "out", f"not remote, outside the local area ({raw})"

    # -------------------------------------------------------------- score
    def score(self, r):
        title = r.get("title") or ""
        desc = r.get("description") or ""
        blob = f"{title}\n{desc}"
        reasons, flags, block = [], [], []
        pts = 10

        fam = max(((n, p) for n, p, rx in self.families if rx and rx.search(title)),
                  key=lambda x: x[1], default=None)
        if fam is None and desc:
            fam_desc = max(((n, p) for n, p, rx in self.families if rx and rx.search(desc[:1500])),
                           key=lambda x: x[1], default=None)
            if fam_desc:
                fam = (fam_desc[0] + " (from description)", fam_desc[1] // 2)
        if fam:
            pts += fam[1]
            reasons.append(fam[0].replace("_", " "))
        else:
            flags.append("title outside the target roles")

        hint = (r.get("domain_hint") or "").lower()
        for name, points, rx in self.bonuses:
            if (hint and hint == name.lower()) or (rx and (rx.search(f"{title} {r.get('company', '')}")
                                                         or (desc and len(rx.findall(desc)) >= 3))):
                pts += points
                reasons.append(name.replace("_", " "))

        label, kpoints, krx = self.kw
        if krx and kpoints:
            hits = len(set(m.group(0).lower() for m in krx.finditer(blob)))
            add = min(kpoints, 2 * hits)
            pts += add
            if add >= 6:
                reasons.append(label)

        spoints, srx = self.senior
        if srx and srx.search(title):
            pts += spoints

        where, why = self.location(r)
        if where in ("local", "remote"):
            pts += self.loc_points
            reasons.append(why)
        elif where == "remote?":
            pts += self.loc_points // 2
            flags.append(why)
        elif where == "unknown" or r.get("lead_only"):
            flags.append(why)  # free-text leads: the location column is a guess, so Claude checks it
        else:
            block.append(why)

        for name, rx, action in self.blockers:
            m = rx.search(blob) if rx else None
            if not m:
                continue
            (block if action == "skip" else flags).append(f"{name}: '{m.group(0)}'")

        floor = int(self.c.get("salary_floor") or 0)
        if floor:
            sal = (r.get("salary") or "").lower()
            nums = [int(x.replace(",", "")) for x in re.findall(r"\b(\d{2,3}(?:,\d{3}))\b", sal)]
            ks = [int(x) * 1000 for x in re.findall(r"\b(\d{2,3})\s?k\b", sal)]
            top = max(nums + ks, default=0)
            if top and top < floor:
                pts -= 10
                flags.append(f"pay tops out near {top:,}")

        age = _age_days(r.get("posted_at", ""))
        if age is not None:
            if age <= 3:
                pts += 5
            elif age > int(self.c.get("max_age_days") or 30):
                pts -= 10
                flags.append(f"posted {age} days ago")

        cap = self.cap_block(r.get("company", ""))
        if cap:
            block.append(cap)

        if r.get("lead_only"):
            flags.append("lead only: read the post for the real role")

        pts = max(0, min(100, pts))
        b = self.c.get("buckets") or {"apply": 72, "review": 52}
        if block:
            bucket = "skip"
        elif pts >= b["apply"] and not flags:
            bucket = "apply"
        elif pts >= b["review"]:
            bucket = "review"
        else:
            bucket = "skip"
        return {"score": pts, "bucket": bucket, "reasons": reasons, "flags": flags + block,
                "blockers": block, "location_fit": where, "at": now_iso(), "by": "rules"}


def _age_days(value: str):
    if not value:
        return None
    v = value.strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
    try:
        if m:
            return (dt.date.today() - dt.date.fromisoformat(m.group(1))).days
        m = re.search(r"(\d+)\+?\s*(day|hour|week|month)", v, re.I)
        if m:
            n, unit = int(m.group(1)), m.group(2).lower()
            return {"hour": 0, "day": n, "week": 7 * n, "month": 30 * n}[unit]
        if re.search(r"today|just now|yesterday", v, re.I):
            return 0 if "today" in v.lower() or "just" in v.lower() else 1
        return (dt.date.today() - dt.datetime.strptime(v[:16].strip(), "%a, %d %b %Y").date()).days
    except (ValueError, KeyError):
        return None


def triage(data, keys=None, rescore=False, scorer: Scorer | None = None) -> dict:
    s = scorer or Scorer()
    counts = {"apply": 0, "review": 0, "skip": 0}
    for k, r in data["jobs"].items():
        if keys is not None and k not in keys:
            continue
        if r.get("status") == "new" or (rescore and r.get("status") == "triaged"):
            if (r.get("triage") or {}).get("by") == "claude" and not rescore:
                continue
            r["triage"] = s.score(r)
            bank.set_status(r, "triaged")
            counts[r["triage"]["bucket"]] += 1
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--explain")
    args = ap.parse_args()
    data = bank.load()
    if args.explain:
        r = data["jobs"][args.explain]
        print(json.dumps(Scorer().score(r), indent=1))
        return
    counts = triage(data, rescore=args.all)
    bank.save(data)
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
