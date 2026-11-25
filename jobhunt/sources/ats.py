"""Company career boards through their public JSON APIs (no keys, no login).

Greenhouse, Ashby, Lever, SmartRecruiters and Workday. The watchlist
(jobhunt/config/watchlist.json) names each company's board; only titles matching
the title filter (scoring.json title_include / title_exclude) are kept, so a
600-job board yields a handful of records. These are the public endpoints the
boards publish for job listings; calls are spaced, and a 403/429 from a host
stops that host for the rest of the run.
"""
from __future__ import annotations

import re
import urllib.parse

from common import RateLimited, http_json, polite_sleep, strip_html

DESC_CHARS = 6000


def _keep(title: str, include, exclude) -> bool:
    return bool(include.search(title or "")) and not (exclude and exclude.search(title or ""))


def greenhouse(board: str, company: str, include, exclude) -> list:
    data = http_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true")
    out = []
    for j in data.get("jobs", []):
        if not _keep(j.get("title", ""), include, exclude):
            continue
        out.append({"source": "greenhouse", "ats": "greenhouse", "ats_board": board, "ats_job_id": str(j["id"]),
                    "title": j.get("title", ""), "company": company,
                    "location": (j.get("location") or {}).get("name", ""),
                    "url": j.get("absolute_url", ""), "apply_url": j.get("absolute_url", ""),
                    "posted_at": j.get("first_published") or j.get("updated_at", ""),
                    "description": strip_html(strip_html(j.get("content", "")))[:DESC_CHARS]})
    return out


def ashby(board: str, company: str, include, exclude) -> list:
    data = http_json(f"https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true", timeout=40)
    out = []
    for j in data.get("jobs", []):
        if not j.get("isListed", True) or not _keep(j.get("title", ""), include, exclude):
            continue
        comp = (j.get("compensation") or {}).get("compensationTierSummary", "")
        wp = (j.get("workplaceType") or "").lower()
        out.append({"source": "ashby", "ats": "ashby", "ats_board": board, "ats_job_id": j.get("id", ""),
                    "title": j.get("title", ""), "company": company, "location": j.get("location", ""),
                    "workplace": "remote" if j.get("isRemote") or wp == "remote" else wp,
                    "remote": bool(j.get("isRemote")) or None,
                    "url": j.get("jobUrl", ""), "apply_url": j.get("applyUrl", ""),
                    "posted_at": j.get("publishedAt", ""), "salary": comp,
                    "employment_type": j.get("employmentType", ""),
                    "description": (j.get("descriptionPlain") or strip_html(j.get("descriptionHtml", "")))[:DESC_CHARS]})
    return out


def lever(board: str, company: str, include, exclude) -> list:
    data = http_json(f"https://api.lever.co/v0/postings/{board}?mode=json")
    out = []
    for j in data or []:
        if not _keep(j.get("text", ""), include, exclude):
            continue
        cat = j.get("categories") or {}
        wp = (j.get("workplaceType") or "").lower()
        out.append({"source": "lever", "ats": "lever", "ats_board": board, "ats_job_id": j.get("id", ""),
                    "title": j.get("text", ""), "company": company, "location": cat.get("location", ""),
                    "workplace": wp, "remote": True if wp == "remote" else None,
                    "url": j.get("hostedUrl", ""), "apply_url": j.get("applyUrl", ""),
                    "employment_type": cat.get("commitment", ""),
                    "description": (j.get("descriptionPlain") or "")[:DESC_CHARS]})
    return out


def smartrecruiters(board: str, company: str, include, exclude, queries=("",), country: str = "") -> list:
    out, seen = [], set()
    for q in queries:
        params = {"q": q, "limit": 100}
        if country:
            params["country"] = country
        url = f"https://api.smartrecruiters.com/v1/companies/{board}/postings?" + urllib.parse.urlencode(params)
        for j in http_json(url).get("content", []):
            if j["id"] in seen or not _keep(j.get("name", ""), include, exclude):
                continue
            seen.add(j["id"])
            loc = j.get("location") or {}
            out.append({"source": "smartrecruiters", "ats": "smartrecruiters", "ats_board": board,
                        "ats_job_id": j["id"], "title": j.get("name", ""), "company": company,
                        "location": ", ".join(x for x in (loc.get("city"), loc.get("region")) if x),
                        "remote": True if loc.get("remote") else None,
                        "workplace": "remote" if loc.get("remote") else "",
                        "url": f"https://jobs.smartrecruiters.com/{board}/{j['id']}",
                        "posted_at": j.get("releasedDate", "")})
    return out


_OLD = re.compile(r"30\+", re.I)  # Workday's "Posted 30+ Days Ago"


def workday(tenant: str, wd: str, site: str, company: str, include, exclude,
            queries=("",), spacing=1.5) -> list:
    base = f"https://{tenant}.{wd}.myworkdayjobs.com"
    out, seen = [], set()
    for i, q in enumerate(queries):
        if i:
            polite_sleep(spacing)
        data = http_json(f"{base}/wday/cxs/{tenant}/{site}/jobs",
                         body={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": q})
        for j in data.get("jobPostings", []):
            path = j.get("externalPath", "")
            if not path or path in seen or not _keep(j.get("title", ""), include, exclude):
                continue
            seen.add(path)
            posted = j.get("postedOn", "")
            if _OLD.search(posted):  # "Posted 30+ Days Ago"
                continue
            out.append({"source": "workday", "ats": "workday", "ats_board": f"{tenant}/{site}",
                        "ats_job_id": path.rsplit("_", 1)[-1] if "_" in path else path,
                        "title": j.get("title", ""), "company": company,
                        "location": j.get("locationsText", ""), "url": f"{base}/{site}{path}",
                        "posted_at": posted, "workplace": (j.get("remoteType") or "").lower()})
    return out


FETCHERS = {"greenhouse": greenhouse, "ashby": ashby, "lever": lever,
            "smartrecruiters": smartrecruiters, "workday": workday}


def run(watchlist: list, include, exclude, *, spacing: float, log, search_terms=("",)) -> dict:
    """search_terms: default keyword searches for boards that need one
    (Workday, SmartRecruiters); a watchlist entry's own "queries" wins."""
    found, failures, blocked_hosts = [], [], set()
    terms = tuple(search_terms or ("",))
    for i, c in enumerate(watchlist):
        if c.get("disabled"):
            continue
        kind = c.get("ats", "")
        host = f"{kind}:{c.get('tenant', '')}" if kind == "workday" else kind
        if host in blocked_hosts:
            continue
        if i:
            polite_sleep(spacing)
        try:
            if kind == "workday":
                jobs = workday(c["tenant"], c["wd"], c["site"], c["company"], include, exclude,
                               queries=tuple(c.get("queries") or terms))
            elif kind == "smartrecruiters":
                jobs = smartrecruiters(c["board"], c["company"], include, exclude,
                                       queries=tuple(c.get("queries") or terms), country=c.get("country", ""))
            elif kind in FETCHERS:
                jobs = FETCHERS[kind](c["board"], c["company"], include, exclude)
            else:
                failures.append(f"{c.get('company')} ({kind}): unknown ats")
                continue
        except RateLimited as exc:
            blocked_hosts.add(host)
            failures.append(f"{c['company']} ({kind}): {exc}")
            log(f"ats: {c['company']} refused ({exc}); skipping {host} for this run")
            continue
        except Exception as exc:
            failures.append(f"{c['company']} ({kind}): {type(exc).__name__}")
            log(f"ats: {c['company']} failed: {type(exc).__name__}: {str(exc)[:80]}")
            continue
        for j in jobs:
            j["domain_hint"] = c.get("bonus", "")
        found += jobs
        log(f"ats: {c['company']} ({kind}): {len(jobs)} matching")
    return {"jobs": found, "failures": failures}
