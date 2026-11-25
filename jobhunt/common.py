"""Shared helpers for the job-hunt pipeline (stdlib only, Python 3.9+).

The workspace is the folder that holds this package (`<workspace>/jobhunt/`),
so every path is derived from this file's location. Set JOBHUNT_WORKSPACE to
point the scripts at another workspace (tests and dry runs do this).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import html
import json
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request

PACKAGE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("JOBHUNT_WORKSPACE") or os.path.dirname(PACKAGE))
JOBHUNT = os.path.join(ROOT, "jobhunt")
CONFIG = os.path.join(JOBHUNT, "config")
EXAMPLE_CONFIG = os.path.join(PACKAGE, "config")
BANK_DIR = os.path.join(ROOT, "_jobbank")
BANK_FILE = os.path.join(BANK_DIR, "jobs.json")
RUNS_DIR = os.path.join(BANK_DIR, "runs")
APPLY_CONFIG = os.path.join(ROOT, "apply_mod", "config.json")

# An honest client name; no contact details (the workspace is private).
UA = "apply-mod-jobhunt/1.0 (personal job search; low volume)"


class RateLimited(Exception):
    """The source answered 403/429/999: stop calling that host for this run."""


class SetupNeeded(SystemExit):
    pass


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def today() -> str:
    return _dt.date.today().isoformat()


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        raise SystemExit(f"Corrupt JSON in {path}; fix or restore it before continuing.")


def save_json(path, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def config(name: str, default=None, *, required: bool = False):
    """The user's own jobhunt/config/<name>. The *.example.json files are
    never used as a silent fallback: they describe a fictional person."""
    data = load_json(os.path.join(CONFIG, name), None)
    if data is None:
        if required:
            raise SetupNeeded(f"jobhunt/config/{name} is missing. Build it with the user first: "
                              f"follow jobhunt/SETUP_JOBHUNT.md (examples: jobhunt/config/*.example.json).")
        return default
    return data


def example_config(name: str):
    """The fictional example next to the package (tests, dry runs)."""
    stem = name[:-5] if name.endswith(".json") else name
    return load_json(os.path.join(EXAMPLE_CONFIG, f"{stem}.example.json"), None)


def apply_config() -> dict:
    """apply_mod/config.json (identity and location scope). Missing = {}."""
    return load_json(APPLY_CONFIG, {}) or {}


def http_get(url: str, *, accept: str = "text/html", timeout: int = 20,
             headers: dict | None = None, data: bytes | None = None,
             method: str | None = None, retries: int = 1) -> str:
    h = {"User-Agent": UA, "Accept": accept, "Accept-Language": "en;q=0.9"}
    h.update(headers or {})
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=h, data=data, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                raw = res.read(60_000_000)  # some company boards are several MB
                charset = res.headers.get_content_charset() or "utf-8"
                return raw.decode(charset, errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429, 999):
                raise RateLimited(f"{exc.code} from {urllib.parse.urlsplit(url).hostname}")
            if exc.code in (500, 502, 503, 504) and attempt < retries:
                time.sleep(4)
                continue
            raise
    raise RuntimeError("unreachable")


def http_json(url: str, *, body=None, headers: dict | None = None, timeout: int = 45):
    data = None
    h = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    return json.loads(http_get(url, accept="application/json", headers=h, data=data,
                               method="POST" if body is not None else None, timeout=timeout))


def polite_sleep(base: float) -> None:
    if base > 0:
        time.sleep(base + random.uniform(0, base * 0.6))


def strip_html(value: str) -> str:
    value = re.sub(r"(?is)<(script|style).*?</\1>", " ", value or "")
    value = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>", "\n", value)
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    value = re.sub(r"[ \t\r\f\v]+", " ", value)
    return re.sub(r"\n\s*\n+", "\n", value).strip()


_COMPANY_SUFFIX = re.compile(
    r"\b(inc|llc|l\.l\.c|ltd|corp|corporation|co|company|group|plc|lp|llp|the|holdings|gmbh|ag|sa|bv)\b\.?")


def norm_company(value: str) -> str:
    v = (value or "").casefold().replace("&", " and ")
    v = _COMPANY_SUFFIX.sub(" ", v)
    v = re.sub(r"[^a-z0-9]+", " ", v)
    return re.sub(r"\s+", " ", v).strip()


_TITLE_NOISE = re.compile(
    r"\((?:remote|hybrid|on-?site)[^)]*\)|\s[-–|,]\s*(?:remote|hybrid|on-?site)\b.*$")


def norm_title(value: str) -> str:
    v = (value or "").casefold()
    v = _TITLE_NOISE.sub(" ", v)
    v = re.sub(r"\bsr\b\.?", "senior", v)
    v = re.sub(r"\bjr\b\.?", "junior", v)
    v = re.sub(r"[^a-z0-9]+", " ", v)
    return re.sub(r"\s+", " ", v).strip()


def norm_url(value: str) -> str:
    try:
        p = urllib.parse.urlsplit((value or "").strip())
    except ValueError:
        return ""
    if p.scheme not in ("http", "https") or not p.hostname:
        return ""
    host = p.hostname.lower()
    if host.startswith("www."):
        host = host[4:]
    keep = sorted((k, v) for k, v in urllib.parse.parse_qsl(p.query)
                  if not k.lower().startswith("utm_")
                  and k.lower() not in {"gclid", "fbclid", "ref", "refid", "trackingid", "source", "src",
                                        "trk", "lipi", "currentjobid", "position", "pagenum"})
    return urllib.parse.urlunsplit(("https", host, p.path.rstrip("/"), urllib.parse.urlencode(keep), ""))


def url_key(value: str) -> str:
    return "url:" + hashlib.sha256(norm_url(value).encode()).hexdigest()[:20]


def linkedin_id(value: str) -> str:
    m = re.search(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^/?#]*-)?(\d{6,})", value or "")
    if m:
        return m.group(1)
    m = re.search(r"currentJobId=(\d{6,})", value or "")
    return m.group(1) if m else ""
