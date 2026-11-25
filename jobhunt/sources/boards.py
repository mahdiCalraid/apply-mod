"""Free public job boards and feeds (no keys, no login): Himalayas, Jobicy,
RemoteOK, any RSS job feed the user lists (e.g. We Work Remotely), and the
Hacker News "Who is hiring" thread (Algolia API).

Terms these boards set, which this module keeps: use their public API or feed
(no page scraping), credit the board as the source (each record keeps its
source name and link), call at a low rate (spaced, a few calls per run), and
always apply on the original posting, never through a copy of it.
"""
from __future__ import annotations

import datetime as dt
import html
import re
import urllib.parse
import xml.etree.ElementTree as ET

from common import http_get, http_json, polite_sleep, strip_html

DESC = 4000


def _ts(value) -> str:
    try:
        return dt.datetime.fromtimestamp(int(value), dt.timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        return str(value or "")


def himalayas(queries, include, exclude, country="", allowed=(), spacing=2.0) -> list:
    """country: Himalayas country filter (e.g. a two-letter code); allowed:
    location-restriction strings that count as in scope (plus Worldwide)."""
    out = []
    ok = [a.lower() for a in allowed or ()] + ["worldwide", "anywhere"]
    for i, q in enumerate(queries):
        if i:
            polite_sleep(spacing)
        params = {"q": q}
        if country:
            params["country"] = country
        data = http_json("https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode(params))
        for j in data.get("jobs", []):
            title = j.get("title", "")
            if not include.search(title) or (exclude and exclude.search(title)):
                continue
            restr = j.get("locationRestrictions") or []
            if restr and allowed and not any(any(a in r.lower() for a in ok) for r in restr):
                continue
            sal = ""
            if j.get("minSalary"):
                sal = f"{j.get('currency', 'USD')} {j.get('minSalary')}–{j.get('maxSalary', '')} {j.get('salaryPeriod', '')}".strip()
            out.append({"source": "himalayas", "title": title, "company": j.get("companyName", ""),
                        "location": "Remote (" + ", ".join(restr[:3]) + ")" if restr else "Remote",
                        "workplace": "remote", "remote": True, "url": j.get("applicationLink") or j.get("guid", ""),
                        "posted_at": _ts(j.get("pubDate")), "salary": sal,
                        "employment_type": j.get("employmentType", ""), "query": f"himalayas: {q}",
                        "description": strip_html(j.get("description", ""))[:DESC]})
    return out


def jobicy(tags, include, exclude, geo="", spacing=2.0) -> list:
    out = []
    for i, tag in enumerate(tags):
        if i:
            polite_sleep(spacing)
        params = {"count": 50, "tag": tag}
        if geo:
            params["geo"] = geo
        data = http_json("https://jobicy.com/api/v2/remote-jobs?" + urllib.parse.urlencode(params))
        for j in data.get("jobs", []):
            title = html.unescape(j.get("jobTitle", ""))
            if not include.search(title) or (exclude and exclude.search(title)):
                continue
            out.append({"source": "jobicy", "title": title, "company": j.get("companyName", ""),
                        "location": f"Remote ({j.get('jobGeo', '')})", "workplace": "remote", "remote": True,
                        "url": j.get("url", ""), "posted_at": (j.get("pubDate") or "")[:10],
                        "query": f"jobicy: {tag}", "description": strip_html(j.get("jobDescription", ""))[:DESC]})
    return out


def remoteok(tags, include, exclude, spacing=3.0) -> list:
    out = []
    for i, tag in enumerate(tags):
        if i:
            polite_sleep(spacing)
        data = http_json("https://remoteok.com/api?" + urllib.parse.urlencode({"tag": tag}))
        for j in data[1:] if isinstance(data, list) else []:
            title = j.get("position", "")
            if not include.search(title) or (exclude and exclude.search(title)):
                continue
            out.append({"source": "remoteok", "title": title, "company": j.get("company", ""),
                        "location": j.get("location") or "Remote", "workplace": "remote", "remote": True,
                        "url": j.get("url", ""), "apply_url": j.get("apply_url", ""),
                        "posted_at": (j.get("date") or "")[:10], "query": f"remoteok: {tag}",
                        "description": strip_html(j.get("description", ""))[:DESC]})
    return out


def rss(feeds, include, exclude, spacing=2.0) -> list:
    """feeds: [{"name", "url", "remote"?}]. WWR titles look like 'Company: Title'.
    "remote": true marks every item of a remote-only feed as remote."""
    out = []
    for i, f in enumerate(feeds):
        if i:
            polite_sleep(spacing)
        root = ET.fromstring(http_get(f["url"], accept="application/rss+xml"))
        for item in root.iter("item"):
            title = html.unescape((item.findtext("title") or "").strip())
            company = ""
            if ":" in title and "weworkremotely" in f["url"]:
                company, title = [x.strip() for x in title.split(":", 1)]
            if not include.search(title) or (exclude and exclude.search(title)):
                continue
            desc = strip_html(item.findtext("description") or "")
            if not company:
                m = re.search(r"^(?:Employer|Company):\s*(.+)$", desc, re.M)
                company = m.group(1).strip() if m else f["name"]
            remote = bool(f.get("remote"))
            out.append({"source": f["name"], "title": title, "company": company,
                        "location": (item.findtext("region") or "") + (" (Remote)" if remote else ""),
                        "remote": True if remote else None, "workplace": "remote" if remote else "",
                        "url": (item.findtext("link") or "").strip(),
                        "posted_at": item.findtext("pubDate") or "", "query": f"rss: {f['name']}",
                        "description": desc[:DESC]})
    return out


def hn_who_is_hiring(terms, location_terms=("remote",), max_comments=60) -> list:
    """Raw comments from the latest monthly thread that mention the terms and
    at least one location term (e.g. "remote" or the user's city).
    Comments are free text, so these come back as 'leads' for Claude to read
    (company and title are best guesses from the first line)."""
    loc_rx = re.compile("|".join(re.escape(t) for t in location_terms if t) or ".", re.I)
    hits = http_json("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=5")
    story = next((h for h in hits.get("hits", []) if "who is hiring" in h.get("title", "").lower()), None)
    if not story:
        return []
    sid = story["objectID"]
    out, seen = [], set()
    for term in terms:
        data = http_json("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
            {"tags": f"comment,story_{sid}", "query": term, "hitsPerPage": max_comments}))
        for c in data.get("hits", []):
            if c["objectID"] in seen or c.get("parent_id") != int(sid):
                continue  # top-level comments only (one per company)
            seen.add(c["objectID"])
            text = strip_html(c.get("comment_text", ""))
            first = text.split("\n", 1)[0]
            parts = [p.strip() for p in first.split("|")]
            if not loc_rx.search(text):
                continue
            out.append({"source": "hn_whoishiring", "title": (parts[1] if len(parts) > 1 else first)[:120],
                        "company": parts[0][:80], "location": parts[2][:80] if len(parts) > 2 else "",
                        "url": f"https://news.ycombinator.com/item?id={c['objectID']}",
                        "posted_at": (c.get("created_at") or "")[:10], "query": f"hn: {term}",
                        "lead_only": True, "description": text[:DESC]})
    return out
