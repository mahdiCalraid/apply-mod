# Triage: from a big bank to a short list

The rule score (`jobhunt/triage.py`, weights in the user's `jobhunt/config/scoring.json`) is a sieve. A job is only worth an application after Claude has read it.

## 1. Look at the candidates

```bash
python3 jobhunt/bank.py list --status triaged --bucket apply --limit 40
python3 jobhunt/bank.py list --status triaged --bucket review --limit 25
python3 jobhunt/triage.py --explain <key>     # why a job got its score
```

The score adds up the best title family, the user's bonuses (e.g. preferred industries), keyword hits, location fit, seniority and recency, minus penalties (old posting, pay under the user's floor). Blockers with action `skip`, jobs outside the location scope and companies over their cap are forced to `skip`; `review` blockers and unclear locations cap a job at `review`.

## 2. Read and decide

Take jobs in score order and stop at `caps.json` `per_cycle.triage_reads` (or about three times the day's application budget, whichever is smaller). For each:

1. Read the posting: the bank's `description` if it is long enough, else open `url` (WebFetch for public ATS pages, the user's browser for LinkedIn, as `apply_mod/ANALYZE.md` §1 says).
2. Decide with these questions:
   - **Does it fit what the user wants?** Compare with the Mission and Targeting in `AGENT_INSTRUCTIONS.md`: the kind of work, seniority, engagement type. A title match alone is not enough; read what the person would actually do.
   - **Can the user honestly compete?** Use `_profile/MASTER_RESUME.md` and `_profile/user_facts.json`. A job whose hard requirements are mostly unmet (years of a kind of experience the user lacks, a required certification or license, a stack the user has never used) is `skip` with that reason. One or two honest gaps are fine; the cover letter names them.
   - **Preferred industries** (`scoring.json` `bonuses`): prefer these when two jobs are otherwise close. A bonus, not a filter.
   - **Logistics:** the location really fits `location_rule` (the posting, not the board's label); no hard blocker from `AGENT_INSTRUCTIONS.md`; travel, pay and terms within what the user stated (`FORM_INFORMATION.md` §6); not a staffing-agency repost of a job already in the bank; still open.
   - **Company caps** (`caps.json`): within `per_company` and any company row.
3. Record it:

```bash
python3 jobhunt/bank.py verdict <key> apply  "Analytics engineer, hybrid in the local area; strong match on SQL + dbt" --score 86
python3 jobhunt/bank.py verdict <key> skip   "Requires a certification the user doesn't hold"
python3 jobhunt/bank.py verdict <key> review "Remote unclear: an office city is listed"
```

A `skip` verdict marks the job `skipped` so it never comes back. `review` jobs go in the digest for the user to decide.

## 3. Pick the batch

From `verdict apply` jobs, choose up to the day's budget (`APPLY_LOOP.md` "Budget"). Order: the user's top-priority title families first, preferred industries first among equals, newest first, a mix of companies. For each pick: `python3 jobhunt/bank.py set <key> queued`.

Tell the user the batch in one table (company, title, location, why, link) before applying, unless a standing approval (`jobhunt/config/approval.json`, SKILL.md "Approval rules") covers it. When the user approves the batch in chat, record it in `approval.json` `batches` before submitting any of it (SKILL.md "Approval rules").
