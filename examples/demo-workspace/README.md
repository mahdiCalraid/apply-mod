# Demo workspace (EXAMPLE DATA: everything here is fictional)

This is a small filled-in workspace for an invented person, **Jordan Lee** (Denver, CO), so you can see what `/apply setup` produces and try the Apply pane without any real data.

Every name, employer (Northwind Analytics, Brightfield Health, Acme Corp, Globex), school (Front Range State University), link, email (`jordan.lee@example.com`) and phone number (`(555) 010-0100`) is made up. The job posting and its URLs do not exist. Do not use these files for a real application.

## What is in it

| Path | What it shows |
|---|---|
| `apply_mod/config.json` | every key in `engine/CONFIG.md`: identity, name on forms, country and remote scope, location rule, sign-in choices (`use` / `ask` / `never`), one legacy email, document limits and workflow settings, all as Jordan chose them |
| `FORM_INFORMATION.md` | the fact bank, sections 1 to 10, filled in; §7 shows Jordan's own per-category choices (a true answer, "Decline to answer" and one `<ASK>`); a few answers left as `<ASK>` on purpose |
| `AGENT_INSTRUCTIONS.md` | targeting, location scope, Jordan's own hard-blocker list and the stop list |
| `_profile/MASTER_RESUME.md` | the true master resume (analyst turned ML engineer) |
| `_profile/user_facts.json` | one fact `U001`, as the pane would have saved it from a checklist edit |
| `_applications/acme-data-engineer/` | one job: `posting.md`, `checklist.json` (6 requirements with their `skill` names from `engine/skill_taxonomy.json`, no blockers) and `state.json` in the `needs_you` state with one question (with options) and one task, so the To do tab has something to show |
| `_logs/OPPORTUNITY_PIPELINE.md` | the pipeline table (Date, Company — Role, Location, Status, Next action, Follow-up, Link, Notes) with one example row for a submitted application (the Acme job is still `needs_you`, so it has no row yet) |
| `apply_mod/learned/` | empty `answers.json` and `edits.jsonl`, as setup creates them |

The job folder has no resume or cover-letter files and no `receipt.md`; the `state.json` history is illustrative only.

## Try it

1. Point the Apply plugin's `workspace` option at a copy of this folder (do not use it as your own workspace).
2. Open the pane: the Jobs tab lists "Data Engineer, Acme Corp" as needing you, and the To do tab shows the on-call question and the consent task.

## Check the checklist

The scripts expect the installed layout (the engine in `apply_mod/`), so work on a copy in a scratch folder:

```bash
mkdir -p ~/apply-demo && cp -R examples/demo-workspace/. ~/apply-demo/
cp -R engine/. ~/apply-demo/apply_mod/ && cp -R templates ~/apply-demo/apply_mod/templates
cd ~/apply-demo
python3 apply_mod/scripts/validate_checklist.py _applications/acme-data-engineer   # prints OK
python3 apply_mod/scripts/classify_skills.py --check                                # skill names per requirement
python3 apply_mod/scripts/notify_user.py --mode off "Acme: demo notification"       # prints the line only
```

Delete the scratch folder when you are done.
