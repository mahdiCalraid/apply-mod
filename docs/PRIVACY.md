# Privacy

Apply handles the most personal documents a job search has: your resume, contact details, work authorization, salary expectations and equal-opportunity answers. This page explains where that data lives, where it goes, and how to share improvements without sharing yourself.

## What stays local

Everything personal lives in your **workspace folder** (the plugin's `workspace` option) on your own machine:

| file | holds |
|---|---|
| `apply_mod/config.json` | name, contact details, links, location rule, sign-in policy, document and workflow settings |
| `FORM_INFORMATION.md` | standing form answers: work authorization, employers, preferences, equal-opportunity answers, answer bank |
| `AGENT_INSTRUCTIONS.md` | your hard blockers and the roles you target |
| `_profile/` | master resume, LinkedIn PDF (optional), facts learned from your pane edits |
| `_applications/<job>/` | each posting, checklist, tailored documents, state and receipt |
| `_logs/` | the pipeline log |
| `apply_mod/learned/answers.json`, `edits.jsonl` | answers and wording corrections you gave |
| `apply_mod/learned/sites.json`, `apply_mod/skill_taxonomy.json` | your own platform notes and skill list (no personal facts, but yours) |
| `jobhunt/config/`, job bank | your search sources, rules, caps and any standing approval |

The plugin's pane and the engine scripts read and write only these files and make no network calls of their own. The optional `jobhunt/` scripts fetch public job listings from the sources you configure; they send search terms, not your profile.

## What leaves your machine

- **Applications you approve.** When you press Apply, an agent types your details into that employer's form in your Chrome and uploads your documents. That is the point of the tool, and it happens one approved job at a time (or within a standing approval you granted in chat, with your limits).
- **Your Claude conversation.** Like any Claude Code session, the files Claude reads to do the work are sent to Claude as part of the conversation, under your Claude account's terms and settings.
- **Pages Claude opens** in your Chrome (job boards, ATS sites, LinkedIn) see an ordinary browser visit from you.
- **Gmail** (only if you connect it): Claude searches for verification and confirmation emails for your applications and, if you use job discovery, the job-alert emails you already receive. It does not read or summarize other mail.

## What is never collected or shared

- Passwords and one-time codes. You type them yourself, in the agent's tab, and they are never stored.
- Government ID numbers, date of birth, tax, bank or card numbers. They are never asked for or entered.
- Your workspace files. They are never sent to the plugin authors and never committed to this repository; `.gitignore` excludes them, and setup adds them to your workspace's `.gitignore` if it is a git repository.
- Other people's data. The only examples in this repository are fictional (`examples/demo-workspace/`).

## Contributing platform tips safely

The one thing worth sharing back is **platform knowledge**: how a particular applicant-tracking system behaves (where the upload input hides, which dropdowns ignore typing, what the success page says). That lives in `engine/learned/sites.json`, keyed by platform (Workday, Greenhouse, iCIMS, ...), never by employer.

Before you contribute a tip from your own `apply_mod/learned/sites.json`, remove:

- company and employer names, job titles, job or requisition ids, tenant names that identify an employer;
- people's names, email addresses, phone numbers, account names, browser or device ids;
- dates and anything that tells when or where you applied;
- your answers and preferences: which EEO option you chose, your country, city or postal code, which name variant you use, salary, travel, sign-in choices. Describe **the options the form offers**, not the one you picked; refer to config keys (`country`, `full_name`) instead of values;
- full URLs with query strings; use patterns such as `<tenant>.wdN.myworkdayjobs.com/<site>`.

Then check the file:

```
python3 -m json.tool engine/learned/sites.json > /dev/null
grep -n -i -E '@|[0-9]{3}[-. )][0-9]{3}' engine/learned/sites.json
```

Then search it for your own name, city and employers. Keep every safety rule intact: tips may describe user-only steps (passwords, consent ticks, CAPTCHAs, signatures, Easy Apply) but must never describe how to automate them.
