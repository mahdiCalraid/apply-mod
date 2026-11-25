# Master Job Application Form Knowledge Bank

<!--
TEMPLATE. Setup (apply_mod/SETUP.md) fills every <PLACEHOLDER> from your interview answers.
Each field has one line of guidance in an HTML comment: delete the comment once the field is filled.
A field you leave as <ASK> means "the assistant must ask you (a question in the To do tab) when a form needs it".
Section numbers are referenced by the assistant's instruction files: do not renumber.
-->

**Canonical status:** this is the authoritative fact bank for routine application forms. The assistant reads it before every form field and never guesses a fact that is missing here: it asks you and then saves your answer.

Use these values only for a specific application you approved. Do not reproduce the complete bank in chat messages, logs, screenshots or application notes. Never add passwords, one-time codes, MFA secrets, Social Security or national ID numbers, bank details or account-recovery answers to this file.

Every answer here must be true. Applications are sent in your name.

## 1. Personal Information And Contact

- First Name (Preferred): `<FIRST>`  <!-- the name you go by; matches preferred_name in apply_mod/config.json -->
- Last Name (Preferred): `<LAST>`
- Full Name (Preferred): `<FULL NAME>`
- Legal First Name: `<LEGAL FIRST>`  <!-- only if it differs from the preferred name; else repeat the preferred name -->
- Legal Last Name: `<LEGAL LAST>`
- Name Rule: ordinary name fields get the name chosen in `name_on_forms` in `apply_mod/config.json` (`preferred` or `legal`); a field that asks for the legal / official name always gets the legal name; resumes and cover letters use `resume_name`
- Degree / Title suffix: `<Ph.D. / M.B.A. / none>`  <!-- only if you want it shown after your name -->
- Email Address: `<EMAIL>`  <!-- the one address used on all applications; same as email in config.json -->
- Email Verification: portal verification links are read from this inbox (Gmail connector, if connected); codes are never pasted in chat or logs
- Phone Number: `<PHONE>`  <!-- the format forms accept, e.g. (555) 010-0100 -->
- Primary Location: `<City, ST, Country>`  <!-- what to give when a form asks only "where are you located" -->
- City: `<CITY>`
- State / Region: `<STATE>`
- Country: `<COUNTRY>`
- Postal Code: `<ZIP>`
- Full Address: `<STREET, CITY, STATE>`  <!-- optional. Leave <ASK> to be asked each time. -->
- Address Usage Rule: use the full address only when a form requires it; for general location questions give the primary location

## 2. Online Profiles And Websites

- LinkedIn Profile: `<LINKEDIN URL or none>`
- GitHub Profile: `<GITHUB URL or none>`
- Personal / Business Website: `<URL or none>`
- Portfolio / Other Link: `<URL or none>`  <!-- e.g. a publication list, design portfolio, public project -->

## 3. Work Authorization And Eligibility

- Work Authorization Status: `<e.g. Citizen / Permanent resident / Work visa (type) / Other>`  <!-- true status, in your words -->
- Legally authorized to work in `<COUNTRY>`: `<Yes / No>`
- Will now or in the future require visa sponsorship: `<Yes / No>`
- Citizenship: `<Citizen of ... / Not a citizen of ...>`  <!-- answered truthfully when a form asks "Are you a citizen" -->
- Security Clearance: `<None / level and status>`
- Eligible to work for a government contractor or in a role requiring citizenship: `<Yes / No / ASK>`
- Resume work-authorization line: ``  <!-- optional, blank by default: a line in your own words to print in the resume header (e.g. "Authorized to work in <COUNTRY>; no sponsorship needed"). Leave blank for none. -->

## 4. Highest Degree And Education

- Highest Level of Education: `<e.g. Bachelor's / Master's / Doctorate / Some college / High school>`
- Degree 1: `<Degree, field, school, year>`  <!-- must match MASTER_RESUME.md -->
- Degree 2: `<Degree, field, school, year or none>`
- Certifications worth entering in forms: `<name, issuer, year or none>`

## 5. Employment And Experience Snapshot

- Total Years of Relevant Experience: `<N years in <field>, N years overall>`  <!-- be exact; forms often ask this as a number -->
- Current Employer: `<EMPLOYER or "Not currently employed" or "Self-employed">`
- Current Title: `<TITLE>`
- Previous Employers (most recent first, each with title and dates exactly as in MASTER_RESUME.md):
  - `<Employer — Title (Mon YYYY – Mon YYYY)>`
  - `<Employer — Title (Mon YYYY – Mon YYYY)>`

### 5b. Prior-employment questions ("Have you ever worked for X?", "former employee of X", "currently employed by X")

Source: you, `<DATE>`. **Organizations you have worked for (including internships, contract work and the end client of any agency placement):**

- `<ORGANIZATION 1>`
- `<ORGANIZATION 2>`
<!-- One line per organization, including parent company names and well-known former names. Be complete: this list decides every "ever worked for X" answer. -->

For any question about a named company or its group companies / subsidiaries / affiliates, the answer is **Yes only if that organization is in the list above; otherwise a full No.** This applies to "ever worked for", "currently employed by", "former employee", "former contractor" and the same questions about subsidiaries or affiliates. Do not ask the user again. If a question names one on the list, answer Yes and, if asked, use the dates in §5.

Government or regulator employment (paid directly by a government body or regulator, internships included): `<Yes, details / No>`

## 6. Preferences And Availability

- Notice Period / Earliest Start Date: `<e.g. Immediately / 2 weeks / 1 month / a date>`
- Desired Work Setting: `<THE LOCATION RULE IN YOUR WORDS>`  <!-- the same sentence as location_rule in config.json -->
- Willing to work on-site: `<Yes within the location rule / No / ASK>`
- Willing to work hybrid: `<Yes within the location rule / No / ASK>`
- Willingness to Travel: `<None / Up to N%>`  <!-- the standing default. Forms with a fixed list: choose the closest option at or below this; if the role needs more, the assistant asks. -->
- Willing to relocate: `<Yes / No / Only for ...>`
- Salary Floor: `<NUMBER, no symbols / ASK>`  <!-- the lowest you'd accept; the assistant never answers below it -->
- Desired Salary: `<NUMBER, no symbols / none>`  <!-- the figure you'd like. A numeric field gets this (inside the posting's range, the number closest to it); with none recorded, the assistant asks -->
- Free-text Salary Answer: `<e.g. Open / negotiable / $X to $Y / the desired figure>`  <!-- what goes in free-text salary fields, in your words -->
- Salary basis: `<annual USD / hourly / ...>`
- Employment types you accept: `<full-time / contract / contract-to-hire / part-time>`

## 7. Equal Employment Opportunity / Demographics

<!-- Your choice, one category at a time; nothing here is pre-filled. For each line write ONE of:
     - the true answer you want entered on forms that ask,
     - Decline to answer (the assistant picks the option meaning "I don't wish to answer" / "prefer not to say"; wording varies),
     - <ASK> (the assistant asks you each time a form needs it).
-->
- Gender: `<TRUE ANSWER / Decline to answer / ASK>`
- Race / Ethnicity: `<TRUE ANSWER / Decline to answer / ASK>`
- Veteran Status: `<TRUE ANSWER / Decline to answer / ASK>`
- Disability Status: `<TRUE ANSWER / Decline to answer / ASK>`
- Other voluntary self-identification (pronouns, sexual orientation, and the like): `<TRUE ANSWER / Decline to answer / ASK>`
- Rule: the assistant enters exactly what is recorded here. For a category marked `<ASK>` or not listed, it asks you (a question in the To do tab) and never guesses. If a form has no option matching the recorded answer, it asks.

## 8. Dynamic Form Answers Bank

Reusable answers, one row each. The assistant matches a form question to a row by meaning, not exact wording. When you answer a new question while a job is waiting on you, the assistant adds it here (and tells you).

- Question: `Are you legally authorized to work in <COUNTRY>?`
  - Answer: `<Yes / No>`  (same as §3)

- Question: `Will you now or in the future require visa sponsorship?`
  - Answer: `<Yes / No>`  (same as §3)

- Question: `Are you a former employee of <this company>?`
  - Answer: `No` unless the company is in §5b

- Question: `Any pending or completed disciplinary action against you that could affect your employment?`
  - Answer: `<No / Yes, with a short true explanation / ASK>`
  - Scope: disciplinary-action questions only. Non-compete and similar agreements have their own row below. Criminal history, background-check authorization and termination questions are NOT stored: the assistant asks you each time.

- Question: `Are you bound by a non-compete, non-solicitation, confidentiality or other agreement that restricts the work you can take?`
  - Answer: `<No / Yes, with a short true explanation / ASK>`

- Question: `Government employment: have you ever been employed directly by a government or regulator?`
  - Answer: `<same as §5b government line>`

- Question: `Familial relationship with a government employee, or referral by one?`
  - Answer: `<No / Yes / ASK>`

- Question: `Do you have a relative (or close personal relationship) working at <this company>, or any affiliation or conflict of interest with it?`
  - Answer: `<No / Yes, with the companies and a short true explanation / ASK>`

- Question: `Willing to relocate?`
  - Answer: `<same as §6>`

- Question: `What percentage of time are you willing to travel?`
  - Answer: `<same as §6; a higher figure only with your approval>`

- Question: `Do you have experience with <SKILL OR DOMAIN THAT COMES UP OFTEN>?`
  - Answer: `<2 to 4 true sentences: where, what you built or did, with what. Must be supported by MASTER_RESUME.md.>`

- Question: `<ANOTHER RECURRING QUESTION>`
  - Answer: `<YOUR ANSWER>`

## 9. Accomplishments, Honors, And Specific Projects

Short, true, reusable lines for "tell us about an achievement / project" fields. Each must be backed by MASTER_RESUME.md.

- <Theme, e.g. "Process improvement">: `<one or two sentences: what you did and the real result>`
- <Theme>: `<...>`
- Honors and awards:
  - `<Award — issuer (year)>`

## 10. Execution Notes

- If a new form asks a recurring question, save the resolved answer in §8.
- If a portal uses unusual wording for work authorization or demographic questions, add the exact wording and the chosen answer to §8.
- Standard resume filename: `<FILE PREFIX>_Resume.<ext>`; cover letter: `<FILE PREFIX>_Cover_Letter.<ext>` (file_prefix in `apply_mod/config.json`).
- Sign-in: your choices for "Apply/Sign in with LinkedIn" and "Sign in with Google" live in `sign_in` in `apply_mod/config.json` (not here). The assistant never types passwords or codes, and a site's first authorization/consent screen is always yours.
- If a city field is required, fill it. Default city for address fields: `<CITY>`; for metro-area questions: `<METRO AREA or CITY>`.
- Do not close an application tab before submission or an explicit hand-off to you.
