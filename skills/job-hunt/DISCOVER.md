# Discover: fill the job bank from every source

Goal: every job that might fit lands in `_jobbank/jobs.json` once, with its source and query. Dedupe is automatic (LinkedIn id, ATS id, URL, then company + title, then the application history). Paths are relative to the workspace.

## A. Scripted sources: `python3 jobhunt/discover.py`

Run it first (in the background if needed; a full run takes a few minutes). The default window is a week; use `--window day` when cycles run several times a day. All of it uses public job APIs and feeds: no login, no account, no API key, no page scraping.

| Source | What it is | Notes |
|---|---|---|
| `ats` | The company boards in `jobhunt/config/watchlist.json`: Greenhouse, Ashby, Lever, SmartRecruiters, Workday | Clean data with direct apply links. A host that answers 403/429 is skipped for the rest of the run. |
| `boards` | Himalayas, Jobicy, RemoteOK and the RSS feeds in `queries.json` | Remote-heavy. Each board asks to be credited and linked: the record keeps its source and link. Always apply on the original posting, never through the board. |
| `hn` | Hacker News "Who is hiring" (monthly thread) | Free-text leads (`lead_only`); read the comment for the real role, place and link. |

Read the printed summary and the receipt in `_jobbank/runs/`. If a watchlist board failed twice in a row, check its URL and fix it or set `"disabled": true` in `watchlist.json`.

The receipt also holds `browser_plan`: the next LinkedIn searches (rotating through the user's phrases and places, so each gets its turn across cycles) and the user's other browser sites. That is section B.

## B. Browser sources (Claude in Chrome, the user's signed-in profile)

Rules for the whole step:

- Open **one new tab of your own** for the step, pass its tab id on every call, and close it at the end. Never touch the user's tabs.
- **Human pace:** one results page at a time, wait a few seconds between pages, no rapid paging, and stay within `caps.json` `per_cycle.browser_page_loads` (LinkedIn within `per_cycle.linkedin_searches`). Read only results pages; don't open every posting (ANALYZE reads the ones that are picked).
- A bot check, CAPTCHA, "unusual activity" page or sign-in wall ends that site for this cycle. Never solve it, never type a password. Sign-in is only via the methods `apply_mod/config.json` `sign_in` allows (APPLY.md §3); otherwise skip the site.
- Respect each site's terms: if a site says automated access is not allowed and the user hasn't chosen to read it this way, leave it out of `browser_sites`.

Build a JSON list of records (`title`, `company`, `location`, `url` or `linkedin_id`, optional `salary`, `posted_at`, `remote`, `description`), write it to a scratch file outside the workspace's tracked folders, then:

```bash
python3 jobhunt/bank.py add <file.json> --source <name> --query "<what you searched>"
python3 jobhunt/triage.py
```

1. **LinkedIn** (`linkedin_browser`): open each URL in `browser_plan.linkedin` from the latest receipt. Wait about 5 s, then run `jobhunt/browser/linkedin_cards.js` with `javascript_tool` (START 0, then 10, 20 until it prints `end`). It only reads the cards on screen. Save the rows to a `.tsv` file and load them with `python3 jobhunt/bank.py add-tsv <file.tsv> --query "<phrase> @ <place>"` (add `--remote` for remote searches; it triages too). A card marked Applied becomes `already_applied`. If the snippet returns 0 cards, read the page with `get_page_text` and build records by hand. Never click Easy Apply or apply from the results page.
2. **Other job sites** (`browser_plan.sites`, from `queries.json` `browser_sites`): open each URL, read with `get_page_text`, take title, company, location and the posting link, and add them with `--source <site name>`.

## C. Job-alert emails (`gmail_alerts`)

Only if the user said yes during setup and a mail connector is available (the `sign_in_email` mailbox in `apply_mod/config.json`). Each cycle:

1. Search for alert emails from the last few days, for example `from:jobs-noreply@linkedin.com newer_than:3d -subject:("application was" OR "viewed")`, plus alerts from other job sites the user receives.
2. Fetch each message as plain text, save it to a scratch file, and run `python3 jobhunt/sources/gmail_alerts.py <file> [<file> ...]` (LinkedIn alert layouts; it adds and triages). For other layouts, build records by hand and use `bank.py add --source gmail_alerts`.
3. Read only job alerts. Don't open, summarize or act on other mail.

Turning on new saved-search alerts is an account setting: ask the user first, and only then do it on the user's own search pages.

## D. Web search (`websearch`)

Use the web search tool with a few of the queries in `queries.json` `websearch` per cycle (rotate them). Add each real posting URL (not search pages) as a record with `--source websearch`. When one company shows up twice on a public ATS, suggest adding its board to `watchlist.json` (`report.py` lists these).

## E. Jobs the user names

The user may paste a link or name a company. Add the link with `bank.py add --source user`, or (with the user's yes) add the company to `watchlist.json`.
