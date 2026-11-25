# Workspace layout and `config.json` (the contract every engine file follows)

The engine (this folder, installed as `<workspace>/apply_mod/`) knows nothing about any particular person. Everything personal, including every preference, comes from the user's own workspace files, which `/apply setup` creates by asking the user.

## Workspace layout (created by `apply_mod/SETUP.md`)

```
<workspace>/                       the folder the user chose (the mod's `workspace` option)
  AGENT_INSTRUCTIONS.md            the user's standing rules: hard blockers, roles to target and avoid (from templates/)
  FORM_INFORMATION.md              the fact bank for every form field (from templates/; section numbers matter)
  _profile/
    MASTER_RESUME.md               the user's true, complete resume (the only source of resume claims)
    user_facts.json                answers the user gave in the pane (written by the pane)
  _applications/<job-id>/          one folder per job (checklist.json, state.json, documents, receipt.md, ...)
  _logs/OPPORTUNITY_PIPELINE.md    one row per application
  jobhunt/                         optional job discovery (copied by setup; its config/ is the user's)
  apply_mod/                       this engine (copied by setup)
    config.json                    per-user identity and preferences (below). NEVER shared or committed.
    *.md                           instruction files
    skill_taxonomy.json            canonical skill names for the Skills view (editable)
    scripts/                       validators, document builder, skill classifier, submit recorder, notifier
    templates/                     starting points for the user's files
    learned/                       sites.json (the user's platform tips), sites.upstream.json (tips shipped with the plugin),
                                   answers.json and edits.jsonl (personal, never shared)
```

## `apply_mod/config.json`

```json
{
  "full_name": "Alex Rivera",
  "preferred_name": "Alex",
  "name_on_forms": "preferred",
  "resume_name": "ALEX RIVERA",
  "file_prefix": "Alex_Rivera",
  "email": "alex@example.com",
  "phone": "(555) 010-0199",
  "city_state": "Denver, CO",
  "country": "United States",
  "links": { "linkedin": "https://www.linkedin.com/in/alexrivera", "github": "", "website": "" },
  "home_base": "Boulder, CO",
  "remote_scope": "anywhere in the United States",
  "location_rule": "remote anywhere in the United States, or on-site/hybrid within about a one-hour drive of Boulder, CO",
  "nearby_places": ["Denver", "Boulder", "Aurora", "Lakewood", "Longmont", "Broomfield", "Golden"],
  "sign_in_email": "alex@example.com",
  "sign_in": { "linkedin": "ask", "google": "ask" },
  "chrome_profile_hint": "",
  "legacy_emails": [],
  "documents": {
    "resume_max_pages": 2,
    "letter_max_pages": 1,
    "letter_words": [250, 400],
    "page_size": "Letter"
  },
  "workflow": {
    "max_in_progress": 10,
    "follow_up_days": 10,
    "notify": "banner",
    "saved_jobs_remove_closed": "ask"
  }
}
```

| key | meaning |
|---|---|
| `full_name` | legal name (used where a field asks for the legal name) |
| `preferred_name` | the name the user goes by |
| `name_on_forms` | `"preferred"` or `"legal"`: which name goes in ordinary name fields (the user's choice) |
| `resume_name` | the name line of the resume header |
| `file_prefix` | document filenames: `<file_prefix>_Resume.{md,html,pdf,docx}` and `<file_prefix>_Cover_Letter.*` |
| `email`, `phone`, `city_state`, `links` | resume header and form fields; when `links.linkedin` is set it fills LinkedIn-profile fields (an empty link leaves its field blank) |
| `country` | the country the user applies in: phone country code, address format, date conventions |
| `home_base`, `remote_scope`, `location_rule`, `nearby_places` | location scope: `location_rule` is the whole rule in the user's words and always wins; `remote_scope` says where remote jobs count (it is never assumed) |
| `sign_in_email` | the account used for Google sign-in and email verification (Gmail connector) |
| `sign_in.linkedin`, `sign_in.google` | `"use"`, `"ask"` or `"never"`: whether the agent may use "Apply/Sign in with LinkedIn/Google" (account choosers only; a site's first authorization/consent screen is always the user's) |
| `chrome_profile_hint` | optional note on which Chrome profile to use (default `""`) |
| `legacy_emails` | old addresses that must never appear in documents (the validator fails if one does); default `[]` |
| `documents.*` | page limits, cover-letter word range and page size (`"Letter"` or `"A4"`); defaults shown, the user may change them |
| `workflow.max_in_progress` | how many applications may be open at once (open = `approved`, `in_progress` or `needs_you`, as in `STATE.md`; a `ready` job is not open) |
| `workflow.follow_up_days` | follow-up date written in the pipeline log |
| `workflow.notify` | `"banner"`, `"sound"` (banner plus sound), or `"off"`: how `scripts/notify_user.py` alerts the user |
| `workflow.saved_jobs_remove_closed` | `"ask"`, `"yes"` or `"no"`: whether the saved-jobs sweep may remove closed jobs from the user's LinkedIn saved list |

**Defaults.** Only these product keys have defaults, and they are labelled as defaults the user can change: `documents.*` (the values shown above), `workflow.*` (the values shown above), `sign_in.linkedin` and `sign_in.google` (`"ask"`), `legacy_emails` (`[]`) and `chrome_profile_hint` (`""`). A missing one takes its default. Every other key (`full_name`, `preferred_name`, `resume_name`, `file_prefix`, `email`, `phone`, `city_state`, `sign_in_email`, `name_on_forms`, `country`, `remote_scope`, `location_rule`, `home_base`, `nearby_places`, `links`) has **no default**: if it is missing, the agent asks the user (a `question` item, or `SETUP.md` to fill the config), and a script that needs it stops with an error that points to `apply_mod/SETUP.md` (`build_docs.py` and `record_submit.py` need `file_prefix`; `validate_tailoring.py` needs `file_prefix`, `email` and one of `resume_name` / `preferred_name` / `full_name`).

The optional job finder's own product defaults (per-company and per-day caps, read and page-load limits, score buckets) are listed, labelled as defaults the user can change, in `jobhunt/SETUP_JOBHUNT.md` ("Product defaults").

## Where each kind of user choice lives

| choice | file |
|---|---|
| identity, contact, documents, workflow, sign-in | `apply_mod/config.json` |
| standing form answers: work authorization (§3), employers ever worked for (§5b), preferences such as travel, salary floor, start date, relocation (§6), equal-opportunity answers (§7), the answer bank (§8) | `FORM_INFORMATION.md` |
| hard blockers (jobs never to apply to), roles to target and avoid | `AGENT_INSTRUCTIONS.md` |
| true career facts | `_profile/MASTER_RESUME.md` |

## Rules for every engine file

1. **No personal facts or personal preferences in engine files.** No names, emails, phones, places, employers, schools, credentials, immigration status, projects, products, industries or role focus of any real person. Refer to the config key, a `FORM_INFORMATION.md` section, `AGENT_INSTRUCTIONS.md` or `_profile/MASTER_RESUME.md` instead.
2. **No preference is assumed.** Where a choice belongs to the user (EEO answers, sign-in method, hard blockers, location, page limits, travel, salary), read it from the user's files; if it is missing, ask the user (a `question` item), never pick a value on their behalf. Product defaults are allowed only where this file lists them, and must be labelled as defaults the user can change.
3. **Paths** are relative to the workspace root. Never write an absolute path.
4. **Filenames:** `<file_prefix>_Resume` and `<file_prefix>_Cover_Letter`, never a literal name.
5. **Safety and honesty rules are fixed** (not preferences): never invent or inflate claims; never type passwords or one-time codes; never solve CAPTCHAs; never tick consent, terms, privacy, arbitration or acknowledgement boxes and never e-sign (the user does those, in the agent's own tab); never grant a site's first authorization/consent screen; never enter government ID, tax, bank or card numbers or a date of birth; LinkedIn Easy Apply is not automated (LinkedIn's terms prohibit it): prepare the documents and answers and hand it to the user; one tab per agent, explicit tab ids, never touch another agent's tab; one agent per job writing only inside its job folder; a submission counts only on visible proof.
6. **Examples** must be fictional (Acme, Jordan Lee, Alex Rivera, example.com, 555 numbers).
7. The only per-person engine file is `config.json`; everything else must work for any user once the workspace is set up.
