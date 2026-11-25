# Apply Mod — Design Spec

What the Apply mod does and the rules every engine file follows. Identity and preferences (names, email, phone, country, location rule, file prefix, sign-in account and sign-in choices, document limits, workflow settings) come from `apply_mod/config.json` (`apply_mod/CONFIG.md`); standing answers come from `FORM_INFORMATION.md`; the user's hard blockers and targeting come from `AGENT_INSTRUCTIONS.md`; paths are relative to the workspace root (the folder that holds `apply_mod/`).

## 1. What it does

You give it one job posting. It shows you, requirement by requirement, how you match. You adjust and explain. You press **Apply**. It tailors your resume and cover letter, opens the application in Chrome, fills it, uploads the files, submits, and records the receipt. Anything that needs you (a password, a consent tick, an answer only you know) becomes an item in the pane's To do tab and a notification, while the agent goes on with other approved jobs.

**Not in scope:** scoring a pipeline and outreach to people. Discovering jobs is not part of this mod; the optional `jobhunt/` folder in the workspace can feed jobs into it (ANALYZE → TAILOR → APPLY).

## 2. The flow, screen by screen

All screens live in one **Apply pane** beside the chat in the Claude Code desktop app (To do, Skills and Jobs tabs).

### 2.1 Add a job
- Type `/apply <url>` in the chat, or paste a URL into the pane's input.
- Claude opens the posting in Chrome and saves its full text to the job folder (`posting.md`). LinkedIn postings are read in your logged-in Chrome, one page view, the same as you reading it.
- If the page can't be read (expired, login wall, bot check), Claude stops and asks you in the chat to paste the posting text there (the pane itself only takes a URL).
- **Duplicate check:** if this company + role already exists in `_applications/` or `_logs/OPPORTUNITY_PIPELINE.md` as submitted, the analysis records it (`job.duplicate_note`) and the pane shows it as a warning on the job. Pressing Apply on such a job makes Claude stop and ask in the chat before applying again (APPLY §1); the pane has no separate "apply again" button.

### 2.2 The qualification checklist
Claude extracts every requirement from the posting and matches each against your evidence. Each row shows:

| Field | What it is |
|---|---|
| Requirement | Short name, e.g. "5+ yrs Python in production" |
| Quote | The exact line from the posting (verified to exist in `posting.md`) |
| Weight | Required / Preferred |
| Skill | The canonical skill it belongs to (`apply_mod/skill_taxonomy.json`), so the same skill merges across jobs |
| Status | ✅ Have it · 🟡 Kind of have it · ❌ Don't have it |
| Evidence | Which resume lines, user facts or claim-catalog IDs support it |
| Reasoning | Why Claude chose that status (always present) |
| Proposed wording | The resume line as it would be rewritten for this job (✅ and 🟡 only) |
| Your note | Text box, shown for 🟡 and ❌ only |

You can:
- change any row's status (Claude's guess is a starting point, not a verdict);
- edit the proposed wording directly (✅ and 🟡);
- write a note (🟡 and ❌) — for 🟡 it guides the rewording, for ❌ it feeds the cover letter.

The top of the pane shows a one-line summary: e.g. "9 required: 6 ✅ 2 🟡 1 ❌ · 4 preferred: 2 ✅ 2 ❌", plus any **hard blockers** found in the posting: the no-gos the user listed in `AGENT_INSTRUCTIONS.md` (never a fixed list), and a location outside the user's `location_rule`. If the user has listed none, the analysis says so and asks. A hard blocker doesn't hide the Apply button; it puts a warning on it.

**Skills view.** The Skills tab lists each skill once across jobs, under its canonical name from `apply_mod/skill_taxonomy.json` (filled into every requirement as `skill` + `skill_category` by ANALYZE; `scripts/apply_skill_map.py` writes a reviewed requirement-to-skill map into the checklists and can add new taxonomy entries; `scripts/classify_skills.py` is only a keyword fallback). Each skill shows the evidence found for "have it", the reasons for "kind of have it", and for "don't have it" the reason (by default: nothing found in the profile data) prefilled in the note box, saved only when you press save. An importance bar shows the highest weight any job gives the skill (▰▰▰ must have … ▰▱▱ nice to have). Sort order: have it, kind of have it, don't have it; then most important first. A category filter and an open jobs / all jobs toggle narrow the list. An edit here applies to every job listed and is saved for future jobs.

### 2.3 Documents
Button: **Prepare documents** (**Rewrite documents** once they exist). Claude writes the tailored resume and cover letter (`apply_mod/TAILOR.md`) into the job folder as Markdown, PDF and DOCX; the pane then shows links that open the resume PDF and the cover letter PDF.

The pane does not preview or edit the documents itself. To change one, ask in chat ("shorter cover letter", "lead with my most recent role") or edit the job folder's `.md` file yourself and ask Claude in chat to rebuild the PDF/DOCX (**Rewrite documents** tailors them again from scratch). Not implemented: an in-pane document preview or editor, and drafting answers to application questions before Apply (they are written to `answers.md` while applying).

### 2.4 Apply
Button: **Apply**. Pressing it is your approval to submit *this* application. The job becomes `approved` and an agent starts on it. The pane shows its live state (see §6).

## 3. Tailoring rules

These are the rules the resume and cover-letter generator must follow. They are also the test cases.

1. **✅ Have it → reword to align.** The matching resume bullet is rewritten in the posting's own vocabulary. Same facts, the posting's words. Example: "built multi-agent workflows" → "designed agentic orchestration with tool-calling and evaluation gates" — only if the evidence supports each term.
2. **🟡 Kind of have it → reword to show the adjacent skill.** Rewrite a real bullet to surface the transferable part, in the posting's vocabulary, guided by your note. Never claim the exact thing you don't have. Example: posting wants "Azure ML"; you have GCP Vertex AI and AWS SageMaker → "production ML on major cloud platforms (GCP Vertex AI, AWS SageMaker)" — Azure itself is not named.
3. **❌ Don't have it → not in the resume at all.** The cover letter may mention genuine interest in it or how you'd ramp up, using your note if you wrote one. No vague claims of familiarity.
4. **Truth source.** Every resume line must trace to `_profile/MASTER_RESUME.md`, `_profile/user_facts.json` (what you told the pane), the optional claim catalog (§4.1) if present, or your LinkedIn export. Each generated bullet stores the claim/line it came from (`tailoring.json`). No invented employers, dates, metrics, tools, degrees or outcomes. Claims whose `application_use` or `limitations` say to hold unverified quantitative impact are not used.
5. **Format.** Order of sections stays fixed; only bullets, summary and skills list change. Filenames: `<file_prefix>_Resume.pdf`, `<file_prefix>_Cover_Letter.pdf` (plus `.docx`), with `file_prefix` from `apply_mod/config.json`. Page limits, the cover letter's word range and the page size come from `documents.*` in `apply_mod/config.json` (defaults: resume at most 2 pages, cover letter 1 page and 250–400 words, `"Letter"` paper; the user can change each). Layout comes from `apply_mod/scripts/build_docs.py`; the layout reference is the most recent submitted application's resume in `_applications/`, or `apply_mod/templates/MASTER_RESUME.template.md` when there is none.

## 4. Where your information comes from

| Source | Used for |
|---|---|
| `apply_mod/config.json` | Identity, contact, links, location rule, sign-in choices, document limits, workflow settings |
| `FORM_INFORMATION.md` | Every form field: name, contact, address rules, work authorization (§3), prior employers (§5b), preferences (§6), equal-opportunity answers (§7), answer bank (§8) |
| `AGENT_INSTRUCTIONS.md` | Hard blockers, roles to target and avoid |
| `_profile/MASTER_RESUME.md` | Base resume |
| `_profile/user_facts.json` *(grows over time)* | Everything you told the pane (`apply_mod/USER_FACTS.md`) |
| `_profile/professional_evidence/claim_catalog.json` *(optional, §4.1)* | Evidence for matching and rewording |
| `_profile/professional_evidence/answer_bank.json` *(optional, §4.1)* | Starting drafts for narrative questions |
| `_profile/linkedin.pdf` *(optional, you provide once)* | Extra roles, skills and wording not in the resume |
| `apply_mod/learned/` *(grows over time)* | See §8 |

### 4.1 Optional advanced input: the evidence package

A user who wants finer control over what may be claimed can add `_profile/professional_evidence/`. Neither file is required; every engine file works without them, and the validators check claim references only when the catalog exists.

`claim_catalog.json`:

```json
{
  "claims": [
    {
      "claim_id": "C012",
      "text": "Built a weekly sales-forecast pipeline in Python for a regional retailer.",
      "application_use": "resume, cover letter and forms; hold unverified quantitative impact",
      "limitations": "Team project; the user wrote the feature pipeline, not the model.",
      "safe_reusable_phrasing": "Built the feature pipeline for a weekly sales-forecasting system (Python)."
    }
  ]
}
```

| field | meaning |
|---|---|
| `claim_id` | unique id; checklists and `tailoring.json` cite it as `{ "source": "claim", "ref": "C012" }` |
| `text` | the claim, as true and specific as the user can make it |
| `application_use` | where it may be used (resume, cover letter, forms) and any restriction, e.g. hold unverified quantitative impact |
| `limitations` | what the claim does not cover; never write past it |
| `safe_reusable_phrasing` | wording the user approved; prefer it when using the claim |

`answer_bank.json`: `{ "answers": [ { "answer_id": "A01", "question": "Tell us about a project you led", "draft": "<2–5 true sentences>", "claim_refs": ["C012"] } ] }`. A draft is a starting point for narrative questions; it is adapted to each form and never claims more than its `claim_refs` support.

## Location scope (the location rule in `apply_mod/config.json`; written into the instructions, not coded)

A job is in scope only if it satisfies the user's `location_rule`: the whole rule in the user's words, which always wins. Remote jobs count only where `remote_scope` says they do; on-site or hybrid jobs count when the office satisfies the rule (`home_base` and `nearby_places` help matching; the rule text decides). No country and no remote scope is ever assumed: if the config doesn't state it, the analysis says so and asks. Everything outside the rule is out of scope: it is skipped and, in the saved-jobs sweep, left on the saved list.

- ANALYZE flags an out-of-scope job as an `onsite` blocker; APPLY stops and asks before applying to it.
- The rule is the user's to change: they edit `location_rule`, `remote_scope` and `nearby_places` in `config.json`, and the engine files never name a place.

## Batch approval (a standing approval the user grants and the workspace records)

The user may grant a standing approval for a batch such as the saved-jobs sweep (`SAVED_JOBS.md`), so the agent runs the loop end to end without a per-job Apply press. The grant is recorded in the workspace before the agent acts on it (in `AGENT_INSTRUCTIONS.md`, the sweep's own note, or, for the optional job finder, `jobhunt/config/approval.json`), with the date, the user's words and the scope the user gave; without such a record there is no batch approval and each job waits for its own Apply press. It approves tailoring, filling and submitting for the in-scope jobs of that batch only: jobs the user's sweep named and that passed the location scope. A later sweep needs its own go-ahead. Everything else in this spec still holds: passwords, one-time codes, CAPTCHAs, authorization/consent screens, consent checkboxes, e-signatures and unknown factual answers stop the job at `needs_you`, and the loop moves on to the next job.

## 5. Signing in to job sites

The user chooses, in `apply_mod/config.json`, whether the agent may use each third-party sign-in: `sign_in.linkedin` and `sign_in.google` are `"use"`, `"ask"` or `"never"` (missing means `"ask"`). Tried in this order for each site:

1. **Existing session.** If Chrome is already logged in to the site (or the same platform, e.g. any Workday tenant you've used), continue.
2. **Apply / Sign in with LinkedIn**, when `sign_in.linkedin` is `"use"`. Uses your signed-in LinkedIn session, so no new account and no password. The agent may click LinkedIn's account chooser.
3. **Sign in with Google** as the `sign_in_email` in `apply_mod/config.json`, when `sign_in.google` is `"use"`, using the Google login already in Chrome. The agent may click Google's account chooser.
4. **Apply as guest**, when the site offers it.
5. **Ask.** When a sign-in set to `"ask"` is the way forward, the job pauses with a question ("May I use Sign in with LinkedIn / Google on job sites?": this time, always, never); "always" and "never" are saved to `config.json`.
6. **Pre-filled account creation.** Open the create-account page, fill email, name and any non-secret basics, stop before the password and the create button, and notify you. You finish it (≈30 s); the session is then reused for every later job on that site.

**A site's first authorization / consent screen is always yours**, for LinkedIn and Google alike, whatever `sign_in` says: the first time a site asks to access your LinkedIn profile or Google account, the job pauses as `needs you` (unless guest apply is available) so you approve that site once, in the agent's tab; after that the account chooser is enough.

**Your sign-ins and ticks in your own Chrome windows do not reach the agent's tabs.** Whenever a step needs you (a sign-in, a password, a code, a tick, a CAPTCHA, an e-signature), the agent tells you which agent tab to use, by its title, and leaves that tab open. Do it there, then press **Resume**.

**Email verification:** Claude reads the `sign_in_email` mailbox (Gmail connector; setup checks it works) and clicks verification links. One-time login codes are shown to you to type, not entered by Claude.

**Things Claude never does:** type passwords or one-time codes, solve CAPTCHAs, grant a site's first authorization/consent screen, tick consent, terms, privacy, arbitration or acknowledgement boxes (of any kind, on any application), enter SSN / national ID / bank / card / tax numbers or a date of birth, or sign attestations, background-check authorizations or e-signatures. Each of these is left for you while the agent fills everything else, then the job pauses as `needs you`.

## 6. The queue

Every job has one state (the names are the ones in `apply_mod/STATE.md`):

```
(no state file) ──▶ preparing ──▶ ready ──(you press Apply)──▶ approved ──▶ in_progress ──▶ submitted ✔
                                                                          │
                                                                          ├──▶ needs_you  (sign-in gate, password, code, CAPTCHA, consent tick, signature, unknown answer)
                                                                          │        └──(you resolve, press Resume)──▶ approved ──▶ in_progress
                                                                          └──▶ failed     (posting closed, site error ×3)
```

(Pressing Apply before the documents exist runs `preparing` as part of the application.)

- **Parallel agents.** Several approved jobs can run at once, one agent per job. Each agent opens its own Chrome tab, passes that explicit tab id on every call, never touches another tab, and writes only inside its own job folder. At most `workflow.max_in_progress` jobs (default 10) are open (`approved`, `in_progress` or `needs_you`) at a time.
- **Fill first, stop last.** The agent fills every field it can reach, uploads the documents itself, and answers every routine question from your files. It stops early only at a real gate (password, CAPTCHA, code, account creation, a first authorization/consent screen); otherwise it raises one `needs_you` listing everything left (APPLY §0).
- **needs_you:** the job keeps its Chrome tab open, everything else already filled. The pane's To do tab shows exactly what's needed (questions and tasks) and a **Resume** button, and you get a notification. While it waits, the agent goes on with other approved jobs.
- **Unknown form question:** Claude answers from your files (`FORM_INFORMATION.md`, `config.json`, `user_facts.json`, `learned/answers.json`). If none answers it (a fact such as a start date, relocation, references, or a choice that is yours such as an equal-opportunity answer), it asks rather than guess. Your answer is saved for next time (§8).
- **submitted** only on visible proof: confirmation page text/URL or a confirmation email. `apply_mod/scripts/record_submit.py` writes `receipt.md` (confirmation text, URL, files uploaded) and sets the state. A button click alone never counts.
- After submit, a row is added/updated in `_logs/OPPORTUNITY_PIPELINE.md` (Date | Company — Role | Location | Status | Next action | Follow-up | Link | Notes), with the follow-up date `workflow.follow_up_days` days later (default 10).

### Running while you're away
- Applications run inside an open Claude Code desktop session with this mod loaded. The queue is the `state.json` files on disk: if the session or computer is closed, nothing is lost, and the jobs pick up when you press Resume (or "Resume all that are ready") in the pane.
- Not implemented: an automatic timer that starts approved jobs on its own, keeping the computer awake, and a headless runner that works with the app closed.

### Notifications
Sent whenever a job reaches `needs you` or `failed` (and optionally `submitted`), before the agent moves on, by `apply_mod/scripts/notify_user.py "<message>"`, which alerts you as `workflow.notify` says (`"banner"`, `"sound"` or `"off"`). If the script is unavailable, the PushNotification tool is used when the session has it; otherwise the pane's To do tab and the chat reply are the notification. Not implemented: a daily summary.

## 7. Files per job

```
_applications/<company>-<role-slug>/
  posting.md            # full posting text + URL + date fetched
  checklist.json        # requirements, statuses, skills, evidence, your notes
  tailoring.json        # each resume bullet → source claim/line
  <file_prefix>_Resume.{md,docx,pdf}
  <file_prefix>_Cover_Letter.{md,docx,pdf}
  answers.md            # every form question and the answer given
  receipt.md            # confirmation proof, or the blocker that stopped it
  state.json            # queue state, items for you, history with timestamps
```

Every job folder has the same layout, so earlier applications stay readable and serve as the layout reference for later ones.

## 8. Learning from each application

- **New answers:** every form question you answer while a job is `needs you` is saved to `apply_mod/learned/answers.json` (question pattern → answer, date, which job, its `key`). Recurring factual ones are proposed for `FORM_INFORMATION.md` — you approve the merge.
- **Your edits:** when you change a status, save resume wording or save a note in the pane (on the job or in the Skills view), the change is logged in `apply_mod/learned/edits.jsonl`. Future tailoring reads recent edits as examples of what you prefer. Changes to the documents themselves (made in chat or in the files) are not logged.
- **Your answers become profile facts:** every status change, note or wording edit in the pane is saved at once to `_profile/user_facts.json` (`apply_mod/USER_FACTS.md`). Every later analysis, tailoring and form fill reads it as your own evidence, so you never give the same answer twice.
- **Site notes:** per platform (Workday, Greenhouse, Lever, Ashby, Workable, iCIMS, SmartRecruiters…), what worked: login method, upload techniques, widget quirks, common questions. `apply_mod/learned/sites.json` holds yours; `apply_mod/learned/sites.upstream.json` holds the tips shipped with the plugin. Site notes stay generic (no personal data).
- **Skills:** requirements that keep landing outside the taxonomy are added to `apply_mod/skill_taxonomy.json` (via `scripts/apply_skill_map.py`), so the Skills view keeps merging them.

## 9. How it's built

| Piece | Built as |
|---|---|
| Apply pane, `/apply` command | A Claude Code mod (hooks module: pane, buttons, text fields, state) |
| Requirement extraction, matching, tailoring | Claude in the session, writing the job's JSON/MD files |
| Checks | `scripts/validate_checklist.py`, `scripts/validate_tailoring.py` ("AI writes, code checks") |
| DOCX/PDF generation | `apply_mod/scripts/build_docs.py` (page size and page limits from `documents.*`) |
| Skill names | `apply_mod/skill_taxonomy.json`, `scripts/apply_skill_map.py`, `scripts/classify_skills.py` |
| Browser work | **Claude in Chrome** — your real Chrome, so your Google login and site sessions persist, and it has a file-upload tool for resumes (the app's built-in browser has none) |
| Verification emails | Gmail connector (the `sign_in_email` mailbox) |
| Submissions and alerts | `scripts/record_submit.py`, `scripts/notify_user.py` |
| Queue | `state.json` files on disk; the mod reads them |

Setup verifies that Claude in Chrome is connected and that the Gmail connector reads the `sign_in_email` mailbox.

Recommended: a **separate Chrome profile** just for applications, signed in to the `sign_in_email` account (note it as `chrome_profile_hint` in `apply_mod/config.json`), so the agents' tabs never mix with your own browsing.

## 10. Not implemented

Listed so nobody relies on them: an automatic queue timer, keep-awake while jobs run, a headless runner that works with the app closed, a daily summary notification, and automated LinkedIn Easy Apply (deliberately excluded, §11.4).

## 11. Settled decisions

1. **Which name on applications.** `preferred_name`, `full_name` and `resume_name` in `apply_mod/config.json` are the user's answers from setup; `name_on_forms` says which goes in ordinary name fields, and a field that asks for the legal name always gets `full_name`. If `FORM_INFORMATION.md` or `_profile/MASTER_RESUME.md` disagrees with `config.json`, `config.json` wins for documents and forms, and the agent mentions the mismatch so the user can fix the file.
2. **Resume email.** The resume header carries `email` from `config.json`, even if `_profile/MASTER_RESUME.md` shows another address; addresses in `legacy_emails` never appear in a document (the validator fails if one does).
3. **LinkedIn PDF.** Optional: save your profile (More → Save to PDF) to `_profile/linkedin.pdf` and it is read as extra evidence.
4. **LinkedIn Easy Apply.** LinkedIn's terms prohibit automated applying. When a posting links to the company's own site, the agent applies there; when it's Easy-Apply-only, the job goes to `needs you` with everything pre-written in the job folder for you to paste.
5. **Salary questions.** Answered from the user's own salary answers in `FORM_INFORMATION.md` §6 (floor, desired figure or range, and any free-text phrasing the user gave). When the posting states a range, the agent picks a number inside it that is not below the user's floor and, if the user gave a desired figure, the one closest to it; a free-text field gets the user's own phrasing. With no figure recorded (or a range entirely below the floor), the agent asks (a `question` item). There is no built-in default number.
6. **Separate Chrome profile** for applications: recommended (§9), not required.
