# Apply to one job (Apply mod, phase 3)

The user pressed **Apply** in the pane for `_applications/<id>/`. That press is the user's approval to fill and submit **this one application** (SPEC §2.4). Nothing here authorizes anything for any other job. Work from the workspace root (the folder that holds `apply_mod/`); all paths are relative to it. Identity values (names and `name_on_forms`, email, phone, links, country, file prefix, sign-in email and `sign_in` choices, location rule) come from `apply_mod/config.json`. State file rules: `apply_mod/STATE.md`.

**Standing answers rule.** Work authorization and sponsorship (§3), employers ever worked for (§5b), preferences such as travel, start date, salary and relocation (§6), equal-opportunity answers (§7) and the answer bank, including conduct questions (§8), all live in `FORM_INFORMATION.md`. Answer every routine form question yourself from the user's files (`FORM_INFORMATION.md`, `apply_mod/config.json`, `_profile/user_facts.json`, `apply_mod/learned/answers.json`, `_profile/MASTER_RESUME.md`), matching by meaning, not exact wording. Ask only what none of them answers and cannot be derived from them: add a `question` item (§0 says when). Never guess, and never pick a value on the user's behalf.

## 0. Fill first, stop last

Fill the form as completely as you can and stop only when something that needs the user actually blocks you from going on.

- **Never set `needs_you` on an empty or half-filled form.** A question the user's files don't answer, a consent/terms/arbitration/acknowledgement tick, an e-signature, a field you must not type (identity numbers, date of birth…): leave that one control, note it, and **keep filling** every other field on every page you can reach without submitting. Upload the documents, fill the LinkedIn field, answer the questions the files cover, answer the equal-opportunity questions from §7.
- Only then set **one** `needs_you` listing **all** open items together (STATE.md `items`), with the form otherwise complete and the tab left open. The `needs` line and the receipt of that stop say "everything else is filled and checked".
- **Stop early only for a real gate**, something that physically keeps you from reaching the rest of the form: a password, CAPTCHA, one-time code, account creation, a site's first authorization/consent screen, a sign-in wall. Even then fill everything on the gate page first (email, name), and say plainly in `needs` that the form behind the gate is not filled yet and that you will fill it on Resume.
- **A stop never ends the work.** Notify the user (§7), then go on with the next approved job while this one waits, keeping at most `workflow.max_in_progress` applications open at once (STATE.md: `approved`, `in_progress` and `needs_you` count as open; default 10). Never end a turn just to wait on one job while other approved jobs are queued and the cap allows more.

## 1. Preconditions

1. Read `_applications/<id>/state.json`. If it's `submitted`, stop and say so. If `checklist.json` has a `job.duplicate_note` saying it was already submitted, stop and ask.
2. If `<file_prefix>_Resume.pdf` and `<file_prefix>_Cover_Letter.pdf` are missing, or older than `checklist.json`, follow `apply_mod/TAILOR.md` first (steps 0–5), then come back here.
3. **Location scope:** only apply to jobs that satisfy the location rule in `apply_mod/config.json` (`location_rule`, which always wins; `remote_scope` says where remote jobs count; `home_base` and `nearby_places` are there for matching). Never assume a country or a remote scope the config doesn't state. Everything outside the rule is out of scope. If `checklist.json` has an `onsite` blocker, or the application page shows a work location outside the rule with no remote option the rule accepts, don't apply: set `needs_you` ("Outside the current location scope: <location>. Tell Claude \"apply anyway\" in the chat to override, or dismiss this job") and stop. The user pressing Apply or Resume on a job with that blocker is not an override; only an explicit "apply anyway" in chat is.
4. Write state `in_progress`.
5. Read `FORM_INFORMATION.md` (the fact bank for every field), `_profile/user_facts.json` (the user's own answers from past checklists; for logistics such as travel, remote or start date a newer user fact beats `FORM_INFORMATION.md`), `apply_mod/learned/answers.json`, `apply_mod/learned/sites.json` and `apply_mod/learned/sites.upstream.json` if they exist, and the optional `_profile/professional_evidence/answer_bank.json` (SPEC §4.1) if the workspace has one.

## 2. Find the real application page

Load the Claude in Chrome tools in one ToolSearch call (`tabs_context_mcp, tabs_create_mcp, navigate, get_page_text, read_page, find, form_input, computer, file_upload, javascript_tool`). **Tab hygiene (one tab per agent):** open your own **new tab** with `tabs_create_mcp`, note its `tabId`, pass that explicit `tabId` on every browser call, and never touch, navigate, read or close any other tab (the user's tabs, or tabs belonging to other jobs' agents). Keep your tab open until the job is `submitted` or `needs_you`.

- Open `job.url`. On **LinkedIn**: if the posting has an "Apply" button that goes to the company's site, follow it and apply there. If it is **Easy Apply only**, don't automate LinkedIn: write `answers.md` with every answer prepared, set `needs_you` with "Easy Apply only — the documents and answers are ready in the job folder; finish it on LinkedIn", and stop (SPEC §11.4).
- Company career sites (Workday, Greenhouse, Lever, Ashby, iCIMS, SmartRecruiters, Phenom, Taleo…): find the posting's own Apply button. Save the URL as `apply_url` in `state.json`.
- If the posting is closed or gone: state `failed`, note why, stop.

## 3. Sign in (SPEC §5), in this order

The user's choices are `sign_in.linkedin` and `sign_in.google` in `apply_mod/config.json`: `"use"` (the agent may use that sign-in), `"ask"` (ask first) or `"never"`. A missing key means `"ask"`.

1. **Already signed in** (this site or the same platform): continue.
2. **Apply / Sign in with LinkedIn** ("Apply with LinkedIn", "Autofill with LinkedIn", "Sign in with LinkedIn"), only when `sign_in.linkedin` is `"use"`. It uses the user's already-signed-in LinkedIn session in the Chrome profile you selected (see `chrome_profile_hint` in `apply_mod/config.json`), so there is no new account and no password. You may click LinkedIn's account chooser. If LinkedIn shows the **authorization / consent screen** that grants this site access to the profile (the first time for this site), don't approve it: that screen is always the user's (CONFIG rule 5). If the site also offers guest apply (step 4), use that instead; otherwise fill what the gate page allows and set `needs_you` with a `task` ("Approve LinkedIn access for <site> in the agent's tab titled '<title>', then press Resume"). Also stop for `needs_you` if LinkedIn asks for a password, a verification code or a CAPTCHA, or if the user is not signed in to LinkedIn in that profile. After it, still review every field LinkedIn pre-filled against `FORM_INFORMATION.md` and upload the tailored resume and cover letter (LinkedIn's copy of the profile is not the tailored resume).
3. **Sign in with Google**, only when `sign_in.google` is `"use"`: choose the `sign_in_email` account from `apply_mod/config.json` in Google's account chooser. If Google shows a **consent / "allow access"** screen for this site, don't approve it (always the user's): use guest apply if offered, otherwise set `needs_you` with a `task` ("Approve Google sign-in for <site> in the agent's tab titled '<title>', then press Resume"). Password, 2-step code or CAPTCHA → `needs_you`. If a button does nothing, reload the apply URL and retry once; a button that falls back to an email/password form means a password is genuinely required.
4. **Apply as guest** if offered — prefer it over creating an account, and over asking about a LinkedIn or Google sign-in.
5. **LinkedIn or Google sign-in set to `"ask"` (or missing):** don't click it. If nothing above worked, add a `question` item for each such option the site offers ("May I use Sign in with <LinkedIn | Google> on job sites?", `options`: `["Yes, this time", "Yes, always", "No, never"]`, `key`: `sign-in-linkedin` or `sign-in-google`), and, if the site also offers account creation, prepare that too (step 6) so the user can pick either. On Resume, follow the answer; for "always" or "never", update `sign_in.linkedin` / `sign_in.google` in `apply_mod/config.json` to `"use"` / `"never"` so the user is not asked again. A `"never"` option is simply skipped.
6. **Create account** needed: fill the `sign_in_email` from `apply_mod/config.json`, name and other non-secret fields; leave every password field empty; don't press Create. Set `needs_you` ("Choose a password and create the <site> account in the agent's tab titled '<title>', then press Resume") and stop.
7. **Email verification link:** search Gmail (connector, the `sign_in_email` mailbox) for the site's message from the last hour and open the link in your own tab. **One-time codes:** never type them and never paste them in chat or logs — set `needs_you` ("Enter the code <site> emailed you in the agent's tab titled '<title>'") and stop.

Never type a password, never solve a CAPTCHA (`needs_you`: "Solve the CAPTCHA in the agent's tab titled '<title>'"). **Every `needs_you` also writes `items` (STATE.md): one `question` per missing fact (with `key` and `options` when closed), one `task` per user-only step naming the exact tab.**

**Lesson: the user's sign-ins and ticks in their own Chrome windows do NOT reach your tabs.** Your tab is a separate controlled tab; a sign-in, consent tick, CAPTCHA or code entered anywhere else will not appear in it. So every `task` item and `needs` line must say "in the agent's tab titled '<exact page title>'" and you must leave that tab open and untouched until the user presses Resume.

## 4. Fill the application

Go page by page. On each page: read it (`read_page` / `get_page_text`), fill, check what you filled, then continue. Follow §0: leave only the controls that need the user, and keep going.

- **Uploads are always your job** (resume, cover letter, any other attachment). Never ask the user to upload a file and never make it a `task` item. Upload resume `<file_prefix>_Resume.pdf` (use `.docx` only if PDF is refused), and cover letter `<file_prefix>_Cover_Letter.pdf` when there's a slot, via `file_upload` with the absolute path of the job folder file (the pane's prompt gives you the absolute workspace path; build the path from it, never write it into engine files or logs). If the site parses the resume into fields, review every parsed field against `FORM_INFORMATION.md` and fix mistakes (dates, titles, employers). When the file input is hidden or out of reach, find a way:
  - check `apply_mod/learned/sites.json` and `sites.upstream.json` for the platform's upload tip first;
  - **same-origin iframe:** reach the form through `document.querySelector('<iframe selector>').contentDocument` with `javascript_tool`;
  - **hidden or nested `<input type="file">`:** with `javascript_tool`, move the input into the top document (`document.body.appendChild(input)`), run `find` to get its ref, `file_upload` the file to that ref, move the input back to where it was (`parent.insertBefore(input, nextSibling)`) and dispatch a `change` event; then confirm the page shows the file name;
  - **cross-origin frame:** open the frame's own URL in your tab if the site allows it, or use real clicks on the visible upload control;
  - if the site offers "paste resume text" instead, use it with the text of `<file_prefix>_Resume.md`.
  Only if every technique fails, keep filling the rest, record what you tried in `sites.json`, and say in the final `needs` that the upload could not be done technically (what was tried) so the user can decide whether to retry later or skip the job; that is a report, not a request to upload.
- **Name fields:** `name_on_forms` in `apply_mod/config.json` decides which name goes in ordinary name fields (First / Last / Full name): `"preferred"` → `preferred_name`, `"legal"` → `full_name`. A field that says legal name always gets `full_name`; a "preferred name" field gets `preferred_name`. Split first and last names as `FORM_INFORMATION.md` §1 lists them; if §1 doesn't show the split and it is ambiguous, ask once (`question`, key `name-split`).
- **Contact and profile fields:** `FORM_INFORMATION.md` and `apply_mod/config.json` (`email`, `phone` with the `country`'s calling code, `city_state`, address format for `country`). Mailing address only when required. Fill LinkedIn-profile fields with `links.linkedin` from `apply_mod/config.json` when it is set, and GitHub / website fields from `links` when they are set; when a link is empty, leave its field blank (ask only if the field is required).
- **Work authorization and sponsorship:** answer exactly as `FORM_INFORMATION.md` §3 states, and truthfully on citizenship or status questions. If it isn't stated there, ask: add a `question` item, never guess.
- **Salary:** use the user's own salary answers in `FORM_INFORMATION.md` §6 (salary floor, desired salary, free-text salary answer, basis). A free-text field gets the free-text answer as the user phrased it. A numeric field: if the posting states a range, pick a number inside it that is not below the floor and, when a desired salary is recorded, the one closest to it; with no range, the desired salary. If §6 doesn't give the figure the field needs (no desired salary recorded, or the posting's whole range is below the floor), ask: add a `question` item (key `salary`). Never invent a number and never answer below the floor.
- **Self-identification (all equal-opportunity / demographic questions: gender, race, ethnicity, veteran, disability, pronouns…):** answer exactly as the user answered each category in `FORM_INFORMATION.md` §7, picking the form's option that means the same (the wording varies). There is no default. If §7 is missing, or doesn't cover the category, or the form has no option matching the user's answer, leave that field and ask: a `question` item whose `options` are the form's own options for that question, listed neutrally in the form's order, with a stable `key` (e.g. `eeo-veteran`), so one answer serves every later form.
- **Relatives, affiliations and conflicts of interest** ("Do you have a relative at…", "Are you affiliated with…", "Any conflict of interest…"): answer from what the user recorded in `FORM_INFORMATION.md` §8 (the relatives / affiliations / conflict-of-interest and government-relative rows). If nothing is recorded, ask (`question`, key e.g. `relatives-at-company`); never assume.
- **Narrative questions:** draft from the tailored resume, checklist notes, `_profile/professional_evidence/answer_bank.json` (if the workspace has one), `FORM_INFORMATION.md` §8–9 and `learned/answers.json`. 2–5 sentences, true to the evidence.
- **Prior employment at the company** ("ever worked for X?", "former employee", "currently employed by X"): answer from `FORM_INFORMATION.md` §5b (Yes only for the employers listed there, otherwise No). **Disciplinary-action and similar conduct questions** (termination, non-compete, overtime, and the like): answer from §8. Don't ask the user when the section answers it; if §5b or §8 is missing or doesn't cover the question, ask: add a `question` item, never guess.
- **Factual questions not covered anywhere** (start date, relocation, notice period, references, criminal history, non-compete…): check `FORM_INFORMATION.md` §6 and §8 first, then `user_facts.json` and `learned/answers.json`. If none answers it, don't guess: leave that field, note it, keep filling (§0), and ask all such questions as `question` items in the single `needs_you` at the end.
- **Never enter:** SSN or other national ID, date of birth, bank, card or tax numbers. Never sign an e-signature, attestation or background-check authorization. **Never tick consent, acknowledgement, terms, privacy, arbitration or agreement boxes** (these are the user's to tick). Leave each one, keep filling, and list each as a `task` item naming the exact tab and control in the single `needs_you` at the end (§0).
- Record **every** question and the answer given in `_applications/<id>/answers.md` as you go (`| Page | Question | Answer |`).

## 5. Submit

When the last page is filled: re-read the review page (if any) against `FORM_INFORMATION.md` and the documents; fix anything wrong. If any required consent, acknowledgement, terms or privacy-policy box is still unticked, or any e-signature is unsigned, don't tick or sign it: set `needs_you` with a `task` ("In the agent's tab titled '<title>', tick the consent/acknowledgement boxes, then press Resume") together with every other open item, and stop (§0). Once nothing but the final **Submit** is left (and the user has ticked and signed what they must), press **Submit**.

Submitted counts **only** on visible proof: a confirmation page ("Thank you for applying", "Application received"), or a confirmation email in Gmail within 10 minutes. A click alone is not proof.

## 6. Record

- On visible proof, run:

  ```bash
  python3 apply_mod/scripts/record_submit.py <id> --confirm "<confirmation text as shown>" --confirm-url "<confirmation URL>" --note "<portal, uploads, any human step>"
  ```

  (`--help` lists its other options.) It writes `receipt.md` (date/time, `apply_url`, the confirmation text, confirmation URL, files uploaded, note), sets `state.json` to `submitted`, and adds or updates the job's row in `_logs/OPPORTUNITY_PIPELINE.md` in the pipeline template's columns (Date | Company — Role | Location | Status | Next action | Follow-up | Link | Notes), with the follow-up date `workflow.follow_up_days` after today (default 10). Add a confirmation email subject or anything else notable to `receipt.md` yourself. If the script is unavailable, write the same receipt, state and pipeline row by hand.
- Not submitted: `state.json` → `needs_you` / `failed` with the reason; for `needs_you`, write in `receipt.md` (or `needs`) what is already filled and what is open.
- `apply_mod/learned/sites.json`: for this platform, add what worked (login method, upload technique, widget quirks, notable questions). Keep it a JSON object keyed by platform. Keep it generic: no personal data, so it stays shareable.
- Answers the user supplied while this job was `needs_you`: add each to `apply_mod/learned/answers.json` (`[{ "question", "answer", "job", "date" }]`, with the item's `key`). If one changes a standing preference in `FORM_INFORMATION.md` §6 (travel, work setting, start date, salary), update that line too and note the date. A recurring answer (one the user would give on every form, e.g. an equal-opportunity category or a conduct question) is proposed for `FORM_INFORMATION.md` §7 or §8 in your reply; the user approves the change.

## 7. Tell the user

Every time you set `needs_you` (and on `failed`), notify the user **before** moving on, so they are never left unaware that a job is waiting on them:

```bash
python3 apply_mod/scripts/notify_user.py "<Company>: <what you need, one line>"
```

It alerts the user the way `workflow.notify` in `apply_mod/config.json` says (`"banner"`, `"sound"`, or `"off"`, which is the user's choice to stay silent). If the script is missing or fails, use the PushNotification tool if this session has it (load it with ToolSearch); if neither exists, the pane's To do list and your chat reply are the notification. One line, e.g. "Acme: type the account password in the agent's tab". Don't repeat a notification for the same unchanged need. A `submitted` job may get the same one-line notification ("Acme — submitted"). Then reply in chat with the same line plus where the receipt is.

`needs_you` is justified only by a real gate or user-only step (password, one-time code, CAPTCHA, a site's first authorization/consent screen, account creation, consent/terms ticks, e-signatures, LinkedIn Easy Apply, a location override) or by a fact that none of the user's files answers. Answer every routine form question yourself (see the standing answers rule).

## Resuming

If the prompt says **Resume**, read `state.json`, its `needs` and `items`, check your own open Chrome tab (by its title; or reopen `apply_url` in a new tab of your own), confirm the blocker is cleared, set `in_progress`, and continue from where it stopped. If the user answered questions in the pane or in chat, use those answers and save them as in §6.

- **The tab may be gone or out of reach.** A scheduled run's tabs can disappear when that run ends, and tabs the user works in outside the agent's tab group are invisible to you. Then reopen `apply_url` in your own new tab: a sign-in usually carries over (same Chrome profile). If it doesn't, or the form is fresh again, **refill everything yourself** (§0) and ask only for the gate again, saying why ("your sign-in was in a tab I can't reach; sign in in the agent's tab titled '<title>'"). Never tell the user to open the application link themselves: a freshly opened link shows an empty form.
- If the blocker still isn't cleared, don't wait on it: re-set `needs_you` once (no repeat notification for the same need) and go on with the next job (§0).
