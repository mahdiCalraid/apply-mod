# Learn: make the next cycle better

Run at the end of every cycle (a few minutes, no browser). The search settings are the user's: propose changes in the digest and make them when the user agrees, except the mechanical fixes marked "(no need to ask)".

1. `python3 jobhunt/report.py --days 14`: yield per source and per query, zero-yield queries, watchlist suggestions.
2. **Queries** (`jobhunt/config/queries.json`):
   - A phrase that found 5 or more jobs and none worth applying to over two weeks: propose lowering its priority (`p`) or removing it.
   - Titles of jobs that got an `apply` verdict and aren't covered by a phrase yet: propose adding them.
   - Keep phrases for the user's preferred industries even when their yield is lower; they serve a stated preference.
3. **Watchlist** (`jobhunt/config/watchlist.json`): propose companies `report.py` suggests once their board is known (test it with one request first). Disable a board that failed twice in a row (no need to ask; mention it).
4. **Scoring** (`jobhunt/config/scoring.json`): when Claude's verdicts keep disagreeing with the rule bucket for the same reason (a title pattern that always means a different kind of job, a place scored wrong), propose the pattern change, then `python3 jobhunt/triage.py --all`.
5. **Caps** (`jobhunt/config/caps.json`): add any per-company limit a portal states (no need to ask; it only restricts).
6. **Site notes:** new portal behaviour goes to `apply_mod/learned/sites.json`, generic only (no personal data); answers the user gave go to `apply_mod/learned/answers.json` (APPLY.md §6).
7. **User feedback:** when the user rejects a kind of job or asks for more of another, change `scoring.json` / `queries.json` and note the change, the user's words and the date in that file's `_doc`.
8. **Stale jobs:** `python3 jobhunt/bank.py mark-stale --days 30` (open jobs not seen for 30 days).
