# How Apply works

## Three layers

1. **The mod** (`hooks/register.tsx`) provides:
   - the Apply pane, with **To do**, **Skills** and **Jobs** tabs;
   - the `/apply` command (`/apply <url>`, `/apply setup`, `/apply update`);
   - file watching.

   It reads and writes plain files in your workspace and never talks to a website. Its only plugin option is `workspace`, the absolute path of your workspace folder (empty means the folder Claude Code started in).

2. **The engine** (`engine/`), which `/apply setup` copies into `<workspace>/apply_mod/` and `/apply update` refreshes. It contains:
   - **Instruction files** that Claude follows for each step: `ANALYZE` (posting to checklist), `TAILOR` (documents), `APPLY` (filling the form), `STATE` (the state file), `SETUP` (first-run interview), `SAVED_JOBS` (a LinkedIn saved-jobs sweep), `USER_FACTS`, `SPEC`, and `CONFIG` (the workspace contract).
   - **Scripts** that check Claude's work: "AI writes, code checks."
     - `validate_checklist.py` and `validate_tailoring.py`;
     - `build_docs.py`, which builds the PDF and DOCX with page limits;
     - `sync_user_facts.py`;
     - `classify_skills.py` and `apply_skill_map.py`, which map requirements to canonical skills;
     - `record_submit.py`, which writes the receipt and the pipeline row on proof of submission;
     - `notify_user.py`, which shows a banner or plays a sound when a job needs you.
   - **`skill_taxonomy.json`**: canonical skill names for the Skills view (below).
   - **`learned/sites.json`**: shipped platform tips (below).

3. **Your workspace** is private and never part of this repository:
   - `apply_mod/config.json` (identity and preferences);
   - `FORM_INFORMATION.md` (standing form answers) and `AGENT_INSTRUCTIONS.md` (targeting and hard blockers);
   - `_profile/` (master resume, learned facts);
   - `_applications/<job>/` (one folder per job);
   - `_logs/`;
   - optionally `jobhunt/`.

## `config.json`

`<workspace>/apply_mod/config.json` is the only per-person engine file, written by `/apply setup`. It holds:

- **Identity and contact:** legal and preferred name, which name goes on forms, resume name line, file prefix, email, phone, city, country, links.
- **Location rule:** home base, remote scope, a free-text `location_rule`, nearby places.
- **Sign-in policy:** `sign_in.linkedin` and `sign_in.google`, each `use`, `ask` or `never`; plus a Chrome profile hint and old email addresses that must never appear.
- **Document limits:** pages, cover-letter word range, Letter or A4.
- **Workflow settings:** `max_in_progress`, `follow_up_days`, `notify`, and the saved-jobs cleanup policy.

Every other engine file refers to these keys instead of naming anyone. `engine/CONFIG.md` is the full contract. It also lists where every other user choice lives:

- equal-opportunity answers, work authorization and other standing answers: `FORM_INFORMATION.md`;
- hard blockers and target roles: `AGENT_INSTRUCTIONS.md`;
- career facts: `_profile/MASTER_RESUME.md`.

Missing preferences are asked, never assumed.

## One job, start to finish

1. `/apply <url>`: Claude captures `posting.md` and writes `checklist.json`. Each requirement is marked have / kind of have / don't have, with evidence from your master resume and a canonical skill name. `validate_checklist.py` must pass.
2. You adjust the checklist in the pane, then press **Prepare documents**.
3. Claude writes `tailoring.json` and the resume and cover letter. `build_docs.py` builds the PDFs and `validate_tailoring.py` checks them.
4. You press **Apply**. That approves this one application.
5. An agent opens the application in Chrome, in its own tab, and fills it in. It stops at anything only you can do and writes `state.json` with `items` (questions and tasks). `notify_user.py` alerts you.
6. You answer or do the items, then press **Done — resume** (or **Resume — I've done it**).
7. On visible proof of submission, `record_submit.py` writes `receipt.md` and adds a row to `_logs/OPPORTUNITY_PIPELINE.md`.

## State

Each job has a `state.json` with one of these states: preparing, ready, approved, in_progress, needs_you, submitted, failed.

`needs_you` carries `items`:
- a `question` (free text or options). Its `key` lets the same question be answered once across jobs.
- a `task`: a password, a consent box, a CAPTCHA, a sign-in, an e-signature, an Easy Apply hand-off.

The **To do** tab is these items, gathered from all jobs. `workflow.max_in_progress` caps how many jobs are open at once (approved, in progress or waiting on you). While one job waits, agents keep working on the others.

## The Skills view

Each checklist requirement carries a `skill` name taken from `apply_mod/skill_taxonomy.json`. The taxonomy is a broad starting list that you can edit; `/apply update` never overwrites your copy. The same skill asked for by several jobs therefore shows up **once** in the Skills tab.

For each skill the tab shows:
- your status (have, kind of have, don't have);
- the evidence and reasons;
- how many jobs require it and whether it is required or only preferred.

Rows are sorted by status, then importance, then breadth. Changing a status or note there applies it to every job in the group and saves it to your profile.

When no taxonomy entry fits, `ANALYZE` maps the requirement to a new skill with `apply_skill_map.py`. That script can also add the new entry to the taxonomy. `classify_skills.py` is only a keyword fallback.

## Learning

Anything you change in the pane (status, notes, wording, answers) is written to `_profile/user_facts.json` and `apply_mod/learned/answers.json`. Edits to wording go to `edits.jsonl`. Later analyses and applications read all of these.

Platform tips work in two layers:
- `learned/sites.upstream.json` holds the tips shipped with the plugin. `/apply update` always refreshes it.
- `learned/sites.json` holds your own notes. It is never overwritten.

## Parallelism

- **One agent per job.** Each agent writes only inside its own job folder. Shared files (pipeline log, answers) are merged afterwards.
- **One tab per agent.** All agents drive the same Chrome through Claude in Chrome. Each one opens its **own tab**, passes an explicit tab id on every call, re-checks the tab's title and URL before acting, and never touches another agent's tab.
- **Your steps happen in the agent's tab.** When a job needs you (sign-in, consent tick, code), the To do item names that tab. On macOS, **Open page in Chrome** brings that tab forward; on other systems it opens the URL in your default browser.

## Optional job discovery

`skills/job-hunt` (a Claude skill) and `jobhunt/` (scripts, source adapters, scheduling helpers and `config/*.example.json`) add automatic discovery:

- they collect postings from sources the user configures into a job bank;
- they triage the postings against the user's own rules;
- they hand good ones to `ANALYZE` / `APPLY`.

The user's settings live in `<workspace>/jobhunt/config/`, which `/apply update` never overwrites. Without a standing approval that the user grants in chat, a cycle asks before every submission. All the engine's safety rules still apply.

## What it will not do

It will not:
- type passwords or codes;
- solve CAPTCHAs;
- tick consent, terms or acknowledgement boxes;
- sign;
- enter ID, tax, bank or card numbers or a date of birth;
- invent experience;
- choose answers that belong to the user;
- automate LinkedIn Easy Apply.
