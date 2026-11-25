# Set up your workspace (`/apply setup`)

You (Claude) follow this file when the user runs `/apply setup`, or when `/apply` is used in a folder that has no `apply_mod/config.json`. It turns an empty folder into a working workspace for one person. The workspace layout and `config.json` keys are defined in `apply_mod/CONFIG.md`; read it first.

Paths below are relative to the **workspace** (the folder that holds `apply_mod/`; the pane's prompt gives you its absolute path). The templates are in `apply_mod/templates/`.

## Ground rules for the whole session

1. **True information only.** Say this to the user at the start, in plain words: "Everything you tell me goes onto real applications, sent in your name. Please give me only true information. If you're unsure about something, say so and I'll leave it blank or ask the question again on a form that needs it. I will never make up a detail to fill a gap."
2. **Never invent.** Not a date, employer, tool, number, degree or answer. A blank or `<ASK>` is always better than a guess. If the user says "put whatever", refuse politely and ask the real question.
3. **Small batches.** Ask at most 3 to 5 short questions at a time, in plain language, with the options in brackets where the answer is a choice. Wait for the answers. Don't dump the whole interview at once. Say how many batches are left.
4. **Neutral questions.** Every preference is the user's choice. List the options evenly, without "my default is", "recommended" or a pre-ticked answer, and record exactly what the user picks. Only the product defaults that `apply_mod/CONFIG.md` lists (document limits and workflow settings) may be offered, and then labelled as defaults the user can change.
5. **Never ask for secrets.** No passwords, one-time codes, SSN or national ID, date of birth, bank or card numbers. If the user volunteers one, don't store it; tell them it isn't needed.
6. **Existing files are never overwritten silently.** If a file you're about to write exists, show the user what is there, and ask: keep it, merge, or replace.
7. **Privacy.** The workspace holds personal data. Never copy it outside the workspace, never paste the whole fact bank into chat, and don't send it to any website. If the workspace is a git repository, add `apply_mod/config.json`, `apply_mod/learned/answers.json`, `apply_mod/learned/edits.jsonl`, `_profile/`, `_applications/`, `_logs/`, `FORM_INFORMATION.md` and `AGENT_INSTRUCTIONS.md` to `.gitignore` (tell the user you did).
8. **Say what you're doing.** Before each step, one line on what it is; after it, what was written and where.

If setup was interrupted, read the files that already exist, tell the user what's done, and continue from the first missing step rather than starting over.

## Step 1. Check prerequisites

Run each check, then give the user one short table: what's OK, what's missing, how to fix it. Don't continue past a **required** item that is missing without telling the user what won't work. Stop and let the user fix required items, then re-check.

| # | Needed | Required? | How you check | If missing, tell the user |
|---|---|---|---|---|
| 1 | **Claude in Chrome** extension, connected | Required | Load the Chrome tools with one ToolSearch call (`tabs_context_mcp, tabs_create_mcp, navigate, get_page_text, read_page, find, form_input, computer, file_upload, javascript_tool`), then call `tabs_context_mcp`. | "Install the Claude in Chrome extension from the Chrome Web Store, sign in to it with your Claude account, then open Chrome and make sure it shows as connected. Tell me when it's done." |
| 2 | **Signed in to your own LinkedIn** in that Chrome | Recommended, not required (many postings and the saved-jobs list are on LinkedIn; without it, add jobs by URL from other sites) | Open a new tab to `https://www.linkedin.com/feed/`, read the page text (just to see whether it shows a feed or a sign-in page), close the tab. Say you're doing this and that you read nothing else. | "Sign in to LinkedIn yourself in Chrome (I never type your password). If you use more than one Chrome profile, tell me which one has your LinkedIn." Record the profile in `chrome_profile_hint`. |
| 3 | **Signed in to your own Google account** in that Chrome | Optional (only matters if the user allows Google sign-in in batch 11) | Ask the user; don't open Google pages. | "Sign in to the Google account you want on applications, in the same Chrome." |
| 4 | **Gmail connector** (to read verification emails) | Optional, recommended | Look for Gmail tools among the available tools, or run one harmless search with a narrow query (for example `newer_than:1d`) and look at the account it returns. Don't read or summarize mail beyond confirming it works. | "Without it I can't click email-verification links, so those jobs will stop and ask you. To add it: Claude settings, Connectors, Gmail. Use the same address you'll apply with." |
| 5 | **python3** | Required (validators and document builder) | `python3 --version` (3.9 or newer). | "Install Python 3 from python.org (or your package manager) and tell me when done." |
| 6 | **Chrome, Chromium or Edge installed** (the document builder prints the PDF with it) | Required for PDFs | Look for the app: macOS `/Applications/Google Chrome.app`, `/Applications/Chromium.app`, `/Applications/Microsoft Edge.app`; Linux `which google-chrome chromium chromium-browser microsoft-edge`; Windows `Program Files` Chrome or Edge. | "Install Google Chrome (or Edge or Chromium). PDFs can't be built without one." |
| 7 | The Apply pane is open | Recommended | Ask: "Do you see the Apply pane beside the chat with To do, Skills and Jobs tabs?" | "Enable the Apply plugin in Claude Code, then open the pane." |

Also confirm the workspace: "Is `<absolute workspace path>` the folder you want to keep your applications in?" It should be a folder the user owns and backs up, not a temporary one.

Report the result in this form, then wait if anything required is missing:

```
Ready: Chrome extension, LinkedIn signed in, python3, Chrome for PDFs
Missing (recommended): Gmail connector, so verification emails will need you
Missing (required): none
```

## Step 2. Interview the user

Ask in the batches below. Keep notes in your head or in a scratch list as you go; **write nothing to disk until step 4**, except that you may save a scratch copy of the answers to `_profile/interview_draft.md` if the user might stop midway (delete it at the end of step 4; it contains personal data).

Read the answers back at the end of each batch in one line ("So: Jordan Lee goes by Jordan, jordan@..., right?") and fix mistakes before moving on.

**Batch 1: who you are (and what goes on forms)**
1. Your full legal name, and the name you go by (preferred name), if different.
2. On ordinary name fields (First name / Last name), which should I enter: your legal name or your preferred name? (A field that asks specifically for the legal name always gets the legal name.) This becomes `name_on_forms` (`legal` or `preferred`).
3. How should the name line on your resume read (for example `JORDAN LEE`, or with a credential like `JORDAN LEE, M.S.`)?
4. The email you want on all applications. Which account will you use to sign in to job sites and receive verification emails, if different? (That becomes `sign_in_email`.) Any old email addresses that must never appear on your documents? (Optional; none is fine. They become `legacy_emails`.)
5. Your phone number, written the way forms accept it.

**Batch 2: links**
1. LinkedIn profile URL, if you have one. (Recommended, not required: when set, it fills LinkedIn-profile fields on forms.)
2. GitHub, personal site, portfolio or any other public link you want on applications (or none).
3. Do you want a LinkedIn profile PDF saved to `_profile/linkedin.pdf`? (LinkedIn: your profile, More, Save to PDF. It gives me extra roles and skills to cite. Optional.)

**Batch 3: where you'll work (country, remote scope, location rule)**
1. Which country are you applying in? (`country`: phone code, address and date formats. The form handling was built mostly on U.S. job sites; elsewhere expect more questions.) City and region for the resume header (`city_state`). Mailing address and postal code: only if you're willing to store them (used only when a form requires them; otherwise I leave `<ASK>` and ask each time).
2. Home base: the place you'd commute from (`home_base`).
3. Remote jobs: do they count for you, and from where? (For example anywhere in your country, only certain states or regions, worldwide, or not at all.) This becomes `remote_scope`, in your words.
4. On-site or hybrid jobs: do they count, and within what commute of home base? (Any distance or time you choose, or not at all.)
5. Willing to relocate? (Yes, no, or only in certain cases.) Travel for work: none, or up to what percentage? (I use the figure you give on forms; if a role needs more, I ask you.)

From the answers, write the `location_rule` sentence in plain English (the whole rule in the user's words; it always wins), and, if the user takes on-site or hybrid jobs, suggest the places within that commute for `nearby_places` (the user confirms or edits the list). Read both back.

**Batch 4: work authorization**
1. Are you legally authorized to work in that country, and what is your status in your own words (citizen, permanent resident, a visa type, other)?
2. Will you now or in the future need visa sponsorship? (Yes or no.)
3. Do you hold a security clearance? If so which level and is it active?
4. Are you a citizen of that country? (Forms ask this separately.)
5. Optional: do you want a work-authorization line printed in your resume header (for example "Authorized to work in <country>; no sponsorship needed"), and in what words? (None is fine; it becomes the `Resume work-authorization line` in `FORM_INFORMATION.md` §3, blank if none.)

**Batch 5: pay, start date, employment terms**
1. Pay: your salary floor (the lowest number you'd accept; I never answer below it), the figure you'd like (I enter it on forms that want a number; inside a posting's range I pick the number closest to it), whether these are annual or hourly and in which currency, and what to write in free-text salary fields (a number, a range, "open / negotiable", in your words). Any you'd rather not store stay `<ASK>` and I ask on the form.
2. Earliest start date or notice period.
3. Which engagement types do you accept: full-time, contract, contract-to-hire, part-time?
4. Are you currently employed? (Fills "current employer" fields; it must match your resume.)
5. How many years of relevant experience do you have in your field, and overall? (A number forms can take.)

**Batch 6: employers you have worked for** (this answers "Have you ever worked for X?" on forms)
Tell the user why it matters: *"If a form asks 'Have you ever worked for <company>?', I'll answer Yes only for the organizations on this list and No for every other company, including its subsidiaries and affiliates. So the list must be complete and true."*
1. List every company, university, government body or organization you've worked for, including internships, contract work and the end client of any agency placement. Include well-known former names and parent companies.
2. For each one: the title and the start and end dates (month and year). I'll put them in the resume and the fact bank. (Ask this per company, one line each; for a long list, take it in groups of five.)
3. Have you ever been employed directly by a government body or a regulator (internships included, or paid directly by them)? Yes or no, with details if yes.
4. Any organization you worked for that you do NOT want listed? Explain that omitting a real employer here would make a "No" answer false, so I won't omit one without a good reason; if the user insists on leaving one out, note it as a question for the user to decide on each form (`<ASK>`) rather than answering No.

Compare this list with the resume in step 3: every employer on the resume must be on this list. Resolve mismatches with the user.

**Batch 7: conduct questions** (forms ask these often; only answer what you can truthfully answer now)
Tell the user: "I'll save a standing answer only for questions where you tell me the true answer. Anything you're unsure of stays `<ASK>` and I'll ask you when a form needs it."
1. Has there ever been a pending or completed disciplinary action against you at work or in a licensing body? (No / Yes with a short true explanation / ask me each time.)
2. Are you bound by a non-compete, non-solicitation, confidentiality agreement or any other agreement that restricts the work you can take? (No / Yes with explanation / ask me each time.)
3. Any relative who works for a government body or for a company you might apply to, or any affiliation or conflict of interest with such a company (matters on some forms)? (No / Yes with which ones / ask me each time.)
4. Criminal history, background-check authorization, drug tests, references and "have you been terminated" are NOT stored. Tell the user: "I'll always ask you those on the form, because the answer depends on the exact wording and your own authorization."

**Batch 8: equal opportunity questions**
Tell the user: "Applications often ask voluntary questions about gender, race or ethnicity, veteran status, disability, and sometimes pronouns or sexual orientation. For each category you choose one of three: a true answer you want entered, 'Decline to answer' (I pick the option that means not disclosing), or 'ask me each time'. There is no preset; whatever you choose is entered on every form that asks."
Ask category by category (gender; race / ethnicity; veteran status; disability; other self-identification) and record exactly what the user says in `FORM_INFORMATION.md` §7. A category the user skips stays `<ASK>`.

**Batch 9: what you're looking for**
1. Which job titles are you targeting? (A few, in order of preference.)
2. Seniority: which levels do you want, and any you don't (for example people-management)?
3. Kinds of company or industries you prefer, if any.
4. A short description of the kind of work you want, in your own words, for the Mission line.

**Batch 10: hard blockers** (jobs I flag and don't apply to unless you say so for that job)
Tell the user: "Hard blockers are your own list. Here are common ones; pick any, none, or add your own. Nothing is selected unless you choose it." Show the list without marking any:
- a security clearance is required (one you don't hold)
- citizenship of a country is required (one you don't have)
- "no visa sponsorship" when you need sponsorship
- defense or military employers
- religious employers
- travel above a percentage you name
- junior or entry-level roles
- people-management roles
- commission-only pay or unpaid trials
- staffing agencies that hide the client
- relocation required
- named companies or industries
- anything else
Record exactly the items the user picks (with any number or name they give) in `AGENT_INSTRUCTIONS.md`; if they pick none, write "none". Jobs outside the location rule are already handled by the location rule, so they are not on this list.

**Batch 11: sign-in**
Explain first: "On some application sites I can use 'Apply with LinkedIn' or 'Sign in with Google' through the accounts already signed in in your Chrome. I only pick the account in the chooser; I never type a password or code. The first time a site asks for permission to your LinkedIn or Google account (a consent or authorization screen), that screen is always yours to approve, whatever you choose here."
1. "Apply/Sign in with LinkedIn": should I use it when offered, ask you each time, or never use it? (`sign_in.linkedin`: `use`, `ask` or `never`.)
2. "Sign in with Google" with the `sign_in_email` account: use, ask each time, or never? (`sign_in.google`.)
3. Which Chrome profile has your sign-ins, if you have more than one? (`chrome_profile_hint`, optional.)

**Batch 12: documents** (product defaults shown; the user may change any)
1. Longest resume, in pages (`documents.resume_max_pages`, default 2).
2. Longest cover letter, in pages (`documents.letter_max_pages`, default 1), and its word range (`documents.letter_words`, default 250 to 400).
3. Paper size: Letter or A4 (`documents.page_size`, default Letter).

**Batch 13: how I work for you** (product defaults shown; the user may change any)
1. How many applications may be open at once (approved, being filled, or waiting on you; jobs whose documents are merely ready don't count)? (`workflow.max_in_progress`, default 10.)
2. How many days after submitting should the pipeline log show a follow-up date? (`workflow.follow_up_days`, default 10.)
3. When a job needs you, how should I alert you: a desktop banner, a banner plus a sound, or no alert (you watch the pane)? (`workflow.notify`: `banner`, `sound` or `off`; default `banner`.)
4. When the saved-jobs sweep finds a closed job in your LinkedIn saved list, may I remove it from the list: ask each time, yes, or no? (`workflow.saved_jobs_remove_closed`: `ask`, `yes` or `no`; default `ask`.)

## Step 3. Get the real resume and build `_profile/MASTER_RESUME.md`

1. Ask: "Please give me your current resume: the path to a file (PDF, Word or text), or paste the text here. If you have an older or longer version with more detail, give me that too. `_profile/MASTER_RESUME.md` should be the complete true record, and I shorten it per job."
2. Read it. PDF: the Read tool. Plain text or Markdown: Read. Word (.docx): extract the text with python3 (`zipfile` and the XML text nodes) or ask the user to export a PDF. If nothing is readable, ask for pasted text. If the user has no resume at all, switch to an interview: take each role one at a time (title, employer, place, dates, what they did, any real results) and write only what they say.
3. Build `_profile/MASTER_RESUME.md` from `apply_mod/templates/MASTER_RESUME.template.md`, using **only** what the resume and the user's answers say:
   - Keep the section order: header, PROFESSIONAL SUMMARY, CORE TECHNICAL STACK & EXPERTISE (or SKILLS), EXPERIENCE (newest first, `### Title`, then `**Employer** | place`, then `*dates*`, then bullets), EDUCATION, and optional CERTIFICATIONS and SELECTED PROJECTS / PUBLICATIONS.
   - Keep the user's facts and wording: employers, titles, dates, degrees, numbers exactly as written. You may fix typos and formatting, never content.
   - No summary on the resume? Don't write one from nothing. Offer a draft built only from the experience section and mark it "(draft, confirm)" until the user approves; remove the mark when they do.
   - Header: name line from `resume_name`, the headline (ask if the resume has none), then city, phone, email and links from the interview. The header contact line is for the master record only: documents take identity from `config.json`.
4. **Ask about gaps, without inventing.** After the first draft, list what you noticed and ask, one short question each:
   - dates missing a month, or a gap longer than about three months between roles (ask only whether the user wants it explained on forms; a gap is not a problem to hide);
   - a role with no bullets or only duties and no outcomes ("Is there a result you can state truthfully, such as a number, a size, a deadline met?"; add only if the user gives one and can stand behind it);
   - skills listed with no matching role ("Where did you use X?"; if the user can't say, leave it out);
   - degrees without a year, schools without a place;
   - older roles, volunteering, side projects, certifications or publications missing from the resume;
   - employers on the resume that are not in the §5b list, or the reverse.
   Add the user's answers in their own words (lightly cleaned up). Anything the user doesn't know stays out.
5. Show the finished file (or the key parts) and ask: "Is every line true? Anything missing or wrong?" Apply corrections. Don't proceed until the user says it's right.

## Step 4. Write the workspace files

Create the folders `_profile/`, `_applications/`, `_logs/`, `apply_mod/learned/` if missing, then write these from the templates and the interview. Fill every placeholder you have an answer for; leave `<ASK>` where the user didn't know or didn't want to store the answer; delete all the template guidance comments. After writing, search each file for leftover `<` placeholders and either resolve or turn them into `<ASK>`.

| File | From | Notes |
|---|---|---|
| `apply_mod/config.json` | `apply_mod/templates/config.example.json` | Replace every example value with the user's answers; keep every key. Batches 1 to 3: `full_name`, `preferred_name`, `name_on_forms`, `resume_name`, `file_prefix` (the name the user wants on file names, with underscores, like `Jordan_Lee`), `email`, `phone`, `city_state`, `country`, `links` (`""` for none), `home_base`, `remote_scope`, `location_rule`, `nearby_places` (`[]` if no on-site/hybrid), `sign_in_email`, `legacy_emails` (`[]` if none). Batch 11: `sign_in.linkedin`, `sign_in.google`, `chrome_profile_hint`. Batch 12: `documents.*`. Batch 13: `workflow.*`. Valid JSON. Run `python3 -c "import json;json.load(open('apply_mod/config.json'))"` to check. |
| `FORM_INFORMATION.md` | `apply_mod/templates/FORM_INFORMATION.template.md` | §1 to §4 from batches 1, 2, 4; §5 and §5b from batch 6 and the resume (dates must match `MASTER_RESUME.md`); §6 from batches 3 and 5; §7 from batch 8, exactly as the user chose each category (`<ASK>` for any skipped); §8 rows from batches 4, 6 and 7, adding a row only for questions the user answered (others stay `<ASK>`); §9 only from true items in the resume or user's words, else leave the section with its heading and one `<ASK>` line; §10 keeps its fixed lines plus the city lines from batch 3 (sign-in lives in `config.json`). Put today's date as the source date in §5b. |
| `AGENT_INSTRUCTIONS.md` | `apply_mod/templates/AGENT_INSTRUCTIONS.template.md` | Mission and targeting from batch 9, location rule (same sentence as `config.json`), the hard-blocker list exactly as picked in batch 10 (or "none"). |
| `_profile/MASTER_RESUME.md` | step 3 | |
| `_profile/user_facts.json` | none | `{ "schema": "apply-user-facts/1", "about": "Written by the Apply pane from your checklist edits; read by ANALYZE, TAILOR and APPLY. See apply_mod/USER_FACTS.md.", "facts": [] }` |
| `_applications/` | none | An empty folder. |
| `_logs/OPPORTUNITY_PIPELINE.md` | `apply_mod/templates/OPPORTUNITY_PIPELINE.template.md` | Table header only (Date, Company — Role, Location, Status, Next action, Follow-up, Link, Notes). |
| `apply_mod/learned/answers.json` | none | `[]` |
| `apply_mod/learned/edits.jsonl` | none | An empty file. |

If `apply_mod/learned/sites.json` is missing, copy it from the engine's default (it holds shareable platform tips, no personal data). `apply_mod/skill_taxonomy.json` ships with the engine as a general starting list for the Skills view; the user may edit it.

Also: `.gitignore` as in rule 7 if the workspace is a git repository. Delete `_profile/interview_draft.md` if you made one.

Then **show the user the three files they should check**, in this order, and ask for a yes or corrections for each: `apply_mod/config.json` (all of it), `FORM_INFORMATION.md` (§1 to §7 and the §8 rows), `AGENT_INSTRUCTIONS.md` (the Targeting, Location Scope and Exclusions And Hard Blockers sections). Tell them: "These are the facts I'll put on real forms. Check them as if you were filling the form yourself. You can change anything later by editing the files or saying so in chat."

## Step 5. Explain how to use it

Tell the user, briefly and in their words:

- **Add a job:** type `/apply <url>` in the chat (or paste the URL into the pane's input). I read the posting, check it against your resume, and show a checklist: each requirement with Have it, Kind of have it or Don't have it, the evidence, and the resume wording I'd use. Change any status, edit the wording or write a note. Your edits are saved to your profile, so you never have to answer the same thing twice.
- **The pane has three tabs:**
  - **To do** lists everything waiting on you: questions I need answered (with buttons or a text box) and tasks only you can do (type a password, tick a consent box, solve a CAPTCHA, sign). Resolve them, then press Resume.
  - **Skills** shows what you've told me about your skills and requirements across jobs (from your notes and edits), so you can see and correct it.
  - **Jobs** lists every job, its state (analyzed, writing documents, documents ready, applying, needs you, submitted, failed) and its buttons: Prepare documents, Apply, Resume.
- **Pressing Apply** is your approval to submit **that one** application, in your name, using the facts in your files. Nothing happens for any other job. At most `workflow.max_in_progress` applications are open at once.
- **When a job needs you,** I alert you the way you chose (`workflow.notify`) and the job shows in the To do tab.
- **What I will never do:**
  - type or store a password, or enter a one-time code (you do that in the tab I leave open for you);
  - solve a CAPTCHA or get around a bot check;
  - tick consent, acknowledgement, terms or agreement boxes, or sign anything electronically (attestations, background-check authorizations, e-signatures): you do those;
  - use LinkedIn Easy Apply (LinkedIn doesn't allow automation): I prepare everything and you finish it on LinkedIn;
  - enter an identity number (national ID, SSN, date of birth), bank or tax details;
  - claim a skill, job, number or degree that isn't in your record;
  - answer a factual question I don't have (I ask you, then save your answer for next time);
  - apply to jobs outside your location rule, or to one of your hard blockers, without you saying so;
  - approve a site's consent or authorization screen for your LinkedIn or Google account.
- **Your answers are saved:** answers you give while a job waits go to `apply_mod/learned/answers.json`, and your edits teach `edits.jsonl`. Both are personal and stay in your workspace.
- **Sharing:** never share `apply_mod/config.json`, `FORM_INFORMATION.md`, `_profile/` or `_applications/`.

## Step 6. Verify, then a dry run

### Verification checklist (run each, report as a list of checkmarks or failures)

1. `apply_mod/config.json` is valid JSON and has every key in `apply_mod/CONFIG.md`, with:
   - identity keys non-empty (`full_name`, `preferred_name`, `resume_name`, `file_prefix`, `email`, `phone`, `city_state`, `country`, `home_base`, `remote_scope`, `location_rule`, `sign_in_email`); empty strings only for unused `links` and `chrome_profile_hint`;
   - `name_on_forms` is `preferred` or `legal`; `sign_in.linkedin` and `sign_in.google` are each `use`, `ask` or `never`;
   - `legacy_emails` and `nearby_places` are lists (either may be empty);
   - `documents.resume_max_pages` and `documents.letter_max_pages` are positive whole numbers, `documents.letter_words` is `[min, max]`, `documents.page_size` is `Letter` or `A4`;
   - `workflow.max_in_progress` and `workflow.follow_up_days` are positive whole numbers, `workflow.notify` is `banner`, `sound` or `off`, `workflow.saved_jobs_remove_closed` is `ask`, `yes` or `no`;
   - every value is what the user chose (read the choice keys back once more).
2. No `<` placeholder or template comment is left in `FORM_INFORMATION.md`, `AGENT_INSTRUCTIONS.md` or `_profile/MASTER_RESUME.md`, except deliberate `<ASK>` markers. List the `<ASK>` markers for the user.
3. The name, email, phone and location are identical in `config.json`, `FORM_INFORMATION.md` §1 and the `MASTER_RESUME.md` header; no address in `legacy_emails` appears in any of them. Employers and dates agree between `MASTER_RESUME.md` and `FORM_INFORMATION.md` §5; every employer is in §5b.
4. `FORM_INFORMATION.md` §7 has one line per category, each exactly the user's choice from batch 8 (a true answer, "Decline to answer", or `<ASK>`). `AGENT_INSTRUCTIONS.md` lists exactly the hard blockers the user picked (or "none").
5. `_profile/user_facts.json` parses with `schema` `apply-user-facts/1` and an empty `facts` list; `apply_mod/learned/answers.json` is `[]`; `_logs/OPPORTUNITY_PIPELINE.md` has the table header with the columns Date, Company — Role, Location, Status, Next action, Follow-up, Link, Notes.
6. **Document build test.** Make a scratch folder `_applications/_setup_test/` holding a one-line `<file_prefix>_Resume.md` (`# <resume_name>` and the contact line only) and a one-line `<file_prefix>_Cover_Letter.md` ("Test."), run `python3 apply_mod/scripts/build_docs.py _applications/_setup_test`, confirm the PDFs exist on the chosen `documents.page_size` (a word-range warning for the one-line letter is expected), then **delete the scratch folder** (you created it; say so). If the build fails, tell the user which prerequisite is missing (Chrome, Chromium or Edge for PDFs).
7. **Notification test.** Run `python3 apply_mod/scripts/notify_user.py --title "Apply" "Setup test"`. Unless `workflow.notify` is `off`, ask whether the user saw (and, for `sound`, heard) it; if not, say which system setting allows notifications for the terminal or Script Editor, or offer to switch to `off`.
8. The Chrome tools work (`tabs_context_mcp` answers) and the pane shows the workspace's jobs list (empty).

Fix anything that fails before moving on.

### Dry run on a sample posting (analysis only)

Ask: "Paste the link to one job you might really apply to. I'll analyze it so you can see how it works. Nothing will be submitted, nothing will be written to any website, and I won't prepare documents."

Then follow `apply_mod/ANALYZE.md` for that URL: capture `posting.md`, build `checklist.json`, run `python3 apply_mod/scripts/validate_checklist.py _applications/<folder>` until it prints `OK`. Stop there: no TAILOR, no APPLY, no account creation, no clicking Apply.

Report: the folder, the counts (for example "9 required: 6 have, 2 partial, 1 missing"), any blockers, and anything in the checklist that looks wrong to you given what the user told you. Ask the user to open the job in the pane's Jobs tab and look at the checklist, change one status and add a note (that shows how the profile learns), and say whether the checklist reads true to them. Then ask whether to keep the folder or delete it (delete only on a yes).

## Step 7. Optional: automatic job discovery

Ask: "Do you also want me to find jobs for you automatically (searching job boards and your LinkedIn saved jobs on a schedule, scoring them against your targets and blockers)? It's optional; you can always add jobs yourself with `/apply <url>`." If the user wants automatic job discovery, follow `jobhunt/SETUP_JOBHUNT.md`. If not, skip it; they can ask for it later.

Finish with: "Setup is done. To apply to a job, type `/apply <url>`, review the checklist, press Prepare documents, review them, then press Apply. Only press Apply for jobs you want sent in your name."

## If something goes wrong

- **A required prerequisite is missing:** stop, say exactly what to install or sign in to, wait.
- **The user is unsure of an answer:** leave `<ASK>`; never guess.
- **The user wants to change an answer later:** edit the file that holds it (see "Where each kind of user choice lives" in `apply_mod/CONFIG.md`), confirm the change in one line, and apply it from then on. A new standing answer from a form goes in `FORM_INFORMATION.md` §8 or §6.
- **A true fact changes** (new job, new phone, moved city): update `config.json`, `FORM_INFORMATION.md` and `MASTER_RESUME.md` together so they stay consistent.
