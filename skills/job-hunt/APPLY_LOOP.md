# Apply loop: queued jobs → submitted applications

Each queued job goes through the Apply mod's own procedures. Browser work is one form at a time, but a job waiting on the user never holds up the others (see "In-progress cap").

## Budget

- **Per day:** at most `jobhunt/config/approval.json` `submissions_per_day` when a standing approval exists, else `caps.json` `per_cycle.submissions_per_day`, counted by the user's local date across every cycle that day. Without a standing approval, only the jobs the user approved count.
- **Per company:** `caps.json` `per_company` and its `companies` rows (and the approval's `per_company` if tighter), counted from `submitted` states in `_applications/*/state.json`.
- Stop the loop early if 3 jobs in a row end in `failed`, or the browser stops responding; tell the user.

## Per job

1. `python3 jobhunt/bank.py show <key>`: take `url` (prefer `apply_url` / the company's own posting over a board copy).
2. **Analyze:** follow `apply_mod/ANALYZE.md` with that URL (posting.md, checklist.json). Then `python3 jobhunt/bank.py set <key> analyzing --folder <folder-name>`.
3. **Skip check after reading the full posting:** if ANALYZE finds an `onsite` blocker or another hard blocker, a closed posting, or mostly unmet required rows, stop here: `python3 jobhunt/bank.py verdict <key> skip "<reason>"`, and write the folder's `state.json` as `failed` with the reason (`apply_mod/STATE.md`).
4. **Tailor:** follow `apply_mod/TAILOR.md` (resume and cover letter as `<file_prefix>_Resume.*` and `<file_prefix>_Cover_Letter.*`; the letter names honest gaps). Lead with the parts of `_profile/MASTER_RESUME.md` that match what this posting asks for. State `ready`.
5. **Apply:** only with approval (SKILL.md "Approval rules"). Follow `apply_mod/APPLY.md` exactly: name fields, uploads, sign-in order, form answers from `FORM_INFORMATION.md`, and every stop it lists (passwords, codes, CAPTCHAs, consent and acknowledgement boxes, e-signatures, identity numbers, LinkedIn Easy Apply, facts nobody has given).
6. **Record:** APPLY.md §6 (receipt.md, state `submitted`, pipeline row, generic site notes in `apply_mod/learned/sites.json`). Then `python3 jobhunt/bank.py set <key> applied "<confirmation shown>"`. If the portal stated a per-company limit, add a row to `jobhunt/config/caps.json` `companies`.
7. **LinkedIn Easy Apply only:** prepare `answers.md`, set `needs_you` per APPLY.md §2, `python3 jobhunt/bank.py set <key> needs_you "Easy Apply"`, move on.

## When the user is needed

- **Fill first, stop last:** a job reaches `needs_you` only with every reachable field filled and the documents uploaded, or at a real gate (password, code, CAPTCHA, account creation, consent tick, e-signature). Never with an empty or half-filled form.
- A `needs_you` never blocks the loop: write its `items` (STATE.md), notify (APPLY.md §7), leave that tab open, `bank.py set <key> needs_you "<what>"`, and **continue with the next job**. Don't end a run to wait for the user while the queue has jobs, the in-progress cap has room and the budget is left.
- Collect every open `needs_you` in the end-of-cycle digest (one line each: company, what is needed, the tab title).
- When the user says one is done, resume it per APPLY.md "Resuming", then go back to the queue.

## In-progress cap

- At most `workflow.max_in_progress` (in `apply_mod/config.json`) **open** applications at once. Open = an `_applications/*/state.json` in `approved`, `in_progress` or `needs_you`. Jobs the user said to park don't count; list them with `python3 jobhunt/bank.py list --status needs_you`.
- Below the cap: start the next queued job. At the cap: start no new ones; only resume open ones or prepare documents (`ready` doesn't count as open).
