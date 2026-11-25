# Set up job discovery (`jobhunt/config/*.json`)

You (Claude) follow this file when the user turns on automatic job discovery, or when a job-hunt run finds `jobhunt/config/scoring.json` or `jobhunt/config/queries.json` missing. It builds the user's own search configuration by asking the user. Paths are relative to the workspace (the folder that holds `apply_mod/` and `jobhunt/`).

Job discovery is optional. The Apply mod works without it; this only fills a job bank (`_jobbank/`) for the user to choose from.

## Ground rules

1. **The examples are fiction.** `jobhunt/config/*.example.json` describe a made-up data engineer (Alex Rivera, near Boulder). They show the format only. Never copy their phrases, companies, places or numbers into the user's files; build every value from the user's answers and files.
2. **No preference is assumed.** Role focus, industries, places, blockers, companies and caps belong to the user. Read them from the user's files first, propose, and let the user confirm or change. A missing answer is asked, never invented.
3. **Small batches.** At most 3 to 5 short questions at a time, with likely options in brackets. Read each batch back in one line before moving on.
4. **Never overwrite silently.** If a `jobhunt/config/<name>.json` already exists, show what is there and ask: keep, merge or replace.
5. **No secrets.** Nothing here needs a password, account or API key. If the user offers one, don't store it.
6. **Privacy.** These files describe the user's job search. Keep them in the workspace; never paste them to a website.

## Step 1. Read what the user already decided

Read, and keep notes (write nothing yet):

| File | What to take |
|---|---|
| `apply_mod/config.json` | `country`, `remote_scope`, `location_rule` (the whole rule; it always wins), `home_base`, `city_state`, `nearby_places`, `workflow.max_in_progress`. If the file is missing, stop: the user runs `/apply setup` first. |
| `AGENT_INSTRUCTIONS.md` | Mission; Targeting (titles, seniority, industries, engagement types); Location Scope; Exclusions And Hard Blockers (clearance, citizenship, defense, companies or industries to avoid, other deal-breakers). |
| `FORM_INFORMATION.md` §6 | Pay floor and travel limit, if stated. |
| `_profile/MASTER_RESUME.md` | Titles the user has held and skills they really have (to *propose* search phrases and keywords, not to decide them). |

## Step 2. Ask the user

**Batch 1: what to find**
1. "These are the titles I'd search for, from your instructions and resume: <list>. Which are top priority, which are secondary, and what's missing?"
2. "Any titles or kinds of role you never want to see?" (examples in brackets drawn from the user's own field: intern, junior, people-management-only, sales quota roles...)
3. "Seniority: which levels fit?" (only if `AGENT_INSTRUCTIONS.md` doesn't say)

**Batch 2: what makes a job better**
1. "Industries or kinds of company to prefer, as a bonus, not a filter?" (`AGENT_INSTRUCTIONS.md` Targeting may already say; "none" is fine.)
2. "Which skills or tools in a posting make it a stronger match?" (propose from the resume)
3. "Companies you want watched every run?" and "Companies to avoid?" (avoid-list goes to `AGENT_INSTRUCTIONS.md` hard blockers if not there yet, with the user's yes.)

**Batch 3: limits**
1. "How many applications at most to one company, in how many days?" (offer a product default: 2 in 30 days)
2. "How many submissions per day at most?" (offer 5) and "How many postings should I read closely per cycle?" (offer 15)
3. "How many pages may I open in your browser per cycle for job sites and LinkedIn searches?" (offer 12 pages, 4 of them LinkedIn searches; keep it human-paced)

**Batch 4: where to look**
1. Remote boards (Himalayas, Jobicy, RemoteOK, We Work Remotely): only if remote work is in scope. "Use them?"
2. "Do you already get job-alert emails (LinkedIn or other sites) in your mailbox? May I read them each cycle with the mail connector?"
3. "Other job sites you use and want me to read in your browser, one page at a time?" (each site's terms apply; skip any the user is unsure about)

### Product defaults (offered as defaults the user can change)

These are the only numbers job discovery proposes on its own; each is offered as a labelled default and the user's answer replaces it.

| Setting | Default | Where it is stored |
|---|---|---|
| Applications to one company | at most 2 in 30 days | `caps.json` `per_company` (`max`, `window_days`) |
| Submissions per day | 5 | `caps.json` `per_cycle.submissions_per_day` |
| Postings read closely per cycle | 15 | `caps.json` `per_cycle.triage_reads` |
| Browser page loads per cycle | 12 | `caps.json` `per_cycle.browser_page_loads` |
| LinkedIn searches per cycle (part of the page loads) | 4 | `caps.json` `per_cycle.linkedin_searches` |
| Score buckets | `apply` at 72 or more, `review` at 52 or more, otherwise `skip` | `scoring.json` `buckets` |
| Oldest posting scored normally | 30 days (older loses points) | `scoring.json` `max_age_days` |

Everything else (titles, keywords, places, `remote_ok`, blockers, pay floor) has no default: it comes from the user's answers and files, or is asked.

## Step 3. Build the files

Write each file only after the user confirms the summary of all four batches. Note today's date and the user's words in each file's `_doc`.

### `jobhunt/config/scoring.json` (format: `scoring.example.json`)

| Key | From |
|---|---|
| `title_include` | One regex covering every target title family (Batch 1). Board results whose titles don't match are dropped, so keep it broad. |
| `title_exclude` | Batch 1 question 2, plus any title-level hard blockers. |
| `families` | One entry per target title group, highest points (about 40) for top priority, lower (about 25 to 35) for secondary. |
| `bonuses` | One entry per preferred industry (Batch 2), about 10 points each. Empty list if none. |
| `keywords` | Skills and tools from Batch 2 (2 points per distinct hit, up to `points`). |
| `seniority` | Batch 1 question 3 (a few points; empty pattern if the user doesn't care). |
| `location.local_places` | Leave `[]` to use `home_base`, `city_state` and `nearby_places` from `apply_mod/config.json`; list places only if the user wants more. |
| `location.local_region_patterns` | Patterns for listings in the home region that need a city check (e.g. the region's abbreviation after a comma and its full name). `[]` if the location rule is remote-only. |
| `location.remote_ok` | Required: `false` if `remote_scope` / `location_rule` says remote jobs are out of scope, `true` if they count. Never leave it out: with no `remote_ok`, triage treats every remote job as unknown (bucket `review` at best, never `apply`). |
| `location.remote_ok_markers` | Words that place a remote job inside `remote_scope` (the country's names and abbreviations, the region names the scope covers, "worldwide"/"anywhere" if the scope allows it). |
| `location.remote_excluded_markers` | Countries and regions outside `remote_scope` that remote listings often name. |
| `location.nationwide_markers` | The country's bare names (a listing of just the country is flagged "confirm it is remote"). |
| `blockers` | From `AGENT_INSTRUCTIONS.md` hard blockers: each "skip these" item becomes a pattern with `"action": "skip"`; soft concerns (travel over the user's limit, unclear terms) use `"action": "review"`. Add a citizenship or work-authorization pattern only if the user's own blockers say so. |
| `salary_floor` | The numeric pay floor from `FORM_INFORMATION.md` §6 (same currency and period as postings in the user's market), else `0` (off). |
| `buckets`, `max_age_days` | Product defaults (see "Product defaults" below); tell the user they can change them. |

### `jobhunt/config/queries.json` (format: `queries.example.json`)

| Key | From |
|---|---|
| `ats_search_terms` | Two or three of the top phrases (used by Workday and SmartRecruiters boards). |
| `himalayas`, `jobicy`, `remoteok`, `rss` | Batch 4 question 1. Set `country` / `geo` / `allowed_restrictions` from `remote_scope` (check each board's documented values; leave empty when unsure). `"enabled": false` when remote is out of scope or the user said no. RSS feeds the user names; `"remote": true` on remote-only feeds. |
| `hn` | `terms`: two to four phrases; `location_terms`: "remote" (if in scope) plus the home city and nearby places. |
| `linkedin_browser.locations` | One `remote: true` entry for the country of `remote_scope` (if in scope), one local entry for `home_base` with a `distance` (miles) matching the location rule. |
| `linkedin_browser.phrases` | Batch 1 titles, `p` 1 for top priority, 2 to 3 for the rest. |
| `browser_sites` | Batch 4 question 3: a search URL template per site with `{q}` (phrase) and `{l}` (place). |
| `websearch` | Four to six web-search queries combining the top titles with `site:` filters for public ATS hosts and the user's places. |

### `jobhunt/config/watchlist.json` (format: `watchlist.example.json`)

For each company from Batch 2, find its public careers board: open its careers page and look at where the job links point (`boards.greenhouse.io/<slug>`, `jobs.ashbyhq.com/<slug>`, `jobs.lever.co/<slug>`, `<tenant>.<wd>.myworkdayjobs.com/<site>`, `jobs.smartrecruiters.com/<id>`). Test each with one request to its public job API before adding it. A company with no supported board is left out; tell the user and suggest adding its jobs through web search instead. Tag a company with `"bonus": "<bonus name>"` when the user said the whole company fits a preferred industry. `{"companies": []}` is valid.

### `jobhunt/config/caps.json` (format: `caps.example.json`)

`per_company` and `per_cycle` from Batch 3. `companies` starts empty; rows are added when a portal states a limit. The number of open applications is not set here: it is `workflow.max_in_progress` in `apply_mod/config.json`.

### Not created at setup

- `jobhunt/config/approval.json` (a standing approval to submit without asking). Only when the user grants one in chat, later; see the job-hunt skill's "Approval rules".
- `jobhunt/config/schedule.json` (what was installed to run cycles on a timer). Only after the user says yes to a schedule.

## Step 4. Check, then a dry run

1. Validate every file: `python3 -c "import json,glob;[json.load(open(f)) for f in glob.glob('jobhunt/config/*.json')]"`.
2. `python3 jobhunt/discover.py --dry-run` (fetches and scores, writes nothing). Show the user the top of the result and the location fit of a few jobs (`python3 jobhunt/triage.py --explain <key>` after a real run).
3. Tune with the user: titles that slipped through, places scored wrong, too many or too few results. Then the first real run: `python3 jobhunt/discover.py`.
4. Tell the user how to change things later: "say 'change my job search' or edit `jobhunt/config/*.json`".

## Changing it later

When the user rejects a kind of job or asks for more of another, edit `scoring.json` / `queries.json`, note the change and date in that file's `_doc`, then `python3 jobhunt/triage.py --all` to re-score open jobs.
