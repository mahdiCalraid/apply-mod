# Master Job Application Form Knowledge Bank

> EXAMPLE DATA: this whole workspace is fictional (Jordan Lee, Northwind Analytics, Brightfield Health, jordan.lee@example.com). Nothing here is a real person.

**Canonical status:** this is the authoritative fact bank for routine application forms. The assistant reads it before every form field and never guesses a fact that is missing here: it asks you and then saves your answer.

Use these values only for a specific application you approved. Do not reproduce the complete bank in chat messages, logs, screenshots or application notes. Never add passwords, one-time codes, MFA secrets, Social Security or national ID numbers, bank details or account-recovery answers to this file.

Every answer here must be true. Applications are sent in your name.

## 1. Personal Information And Contact

- First Name (Preferred): `Jordan`
- Last Name (Preferred): `Lee`
- Full Name (Preferred): `Jordan Lee`
- Legal First Name: `Jordan`
- Legal Last Name: `Lee`
- Name Rule: ordinary name fields get the name chosen in `name_on_forms` in `apply_mod/config.json` (Jordan chose `preferred`); a field that asks for the legal / official name always gets the legal name; resumes and cover letters use `resume_name`
- Degree / Title suffix: `none`
- Email Address: `jordan.lee@example.com`
- Email Verification: portal verification links are read from this inbox (Gmail connector, if connected); codes are never pasted in chat or logs
- Phone Number: `(555) 010-0100`
- Primary Location: `Denver, CO, USA`
- City: `Denver`
- State / Region: `Colorado`
- Country: `United States`
- Postal Code: `80200`
- Full Address: `<ASK>`
- Address Usage Rule: use the full address only when a form requires it; for general location questions give the primary location

## 2. Online Profiles And Websites

- LinkedIn Profile: `https://www.linkedin.com/in/jordan-lee-example`
- GitHub Profile: `https://github.com/jordan-lee-example`
- Personal / Business Website: `none`
- Portfolio / Other Link: `none`

## 3. Work Authorization And Eligibility

- Work Authorization Status: `U.S. citizen`
- Legally authorized to work in United States: `Yes`
- Will now or in the future require visa sponsorship: `No`
- Citizenship: `Citizen of the United States`
- Security Clearance: `None`
- Eligible to work for a government contractor or in a role requiring citizenship: `Yes`
- Resume work-authorization line: ``

## 4. Highest Degree And Education

- Highest Level of Education: `Bachelor's`
- Degree 1: `B.S. in Statistics, Front Range State University (fictional), 2017`
- Degree 2: `none`
- Certifications worth entering in forms: `none`

## 5. Employment And Experience Snapshot

- Total Years of Relevant Experience: `9 years in data and analytics, 4 years in machine learning engineering`
- Current Employer: `Brightfield Health`
- Current Title: `Machine Learning Engineer`
- Previous Employers (most recent first, each with title and dates exactly as in MASTER_RESUME.md):
  - `Northwind Analytics — Senior Data Analyst (Jun 2019 – Feb 2022)`
  - `Northwind Analytics — Data Analyst (Jul 2017 – May 2019)`

### 5b. Prior-employment questions ("Have you ever worked for X?", "former employee of X", "currently employed by X")

Source: Jordan Lee, 2026-11-12. **Organizations you have worked for (including internships, contract work and the end client of any agency placement):**

- Northwind Analytics
- Brightfield Health

For any question about a named company or its group companies / subsidiaries / affiliates, the answer is **Yes only if that organization is in the list above; otherwise a full No.** This applies to "ever worked for", "currently employed by", "former employee", "former contractor" and the same questions about subsidiaries or affiliates. Do not ask the user again. If a question names one on the list, answer Yes and, if asked, use the dates in §5.

Government or regulator employment (paid directly by a government body or regulator, internships included): `No`

## 6. Preferences And Availability

- Notice Period / Earliest Start Date: `2 weeks`
- Desired Work Setting: `Remote anywhere in the United States, or on-site/hybrid within about a one-hour drive of Denver, CO`
- Willing to work on-site: `Yes within the location rule`
- Willing to work hybrid: `Yes within the location rule`
- Willingness to Travel: `Up to 10%`
- Willing to relocate: `No`
- Salary Floor: `115000`
- Desired Salary: `125000`
- Free-text Salary Answer: `Open / negotiable`
- Salary basis: `annual USD`
- Employment types you accept: `full-time, contract-to-hire`

## 7. Equal Employment Opportunity / Demographics

Jordan's choices, category by category (2026-11-12). Each line is a true answer to enter, "Decline to answer", or `<ASK>`.

- Gender: `Decline to answer`
- Race / Ethnicity: `Decline to answer`
- Veteran Status: `I am not a protected veteran`
- Disability Status: `<ASK>`
- Other voluntary self-identification (pronouns, sexual orientation, and the like): `Decline to answer`
- Rule: the assistant enters exactly what is recorded here. For a category marked `<ASK>` or not listed, it asks you (a question in the To do tab) and never guesses. If a form has no option matching the recorded answer, it asks.

## 8. Dynamic Form Answers Bank

Reusable answers, one row each. The assistant matches a form question to a row by meaning, not exact wording. When you answer a new question while a job is waiting on you, the assistant adds it here (and tells you).

- Question: `Are you legally authorized to work in the United States?`
  - Answer: `Yes` (same as §3)

- Question: `Will you now or in the future require visa sponsorship?`
  - Answer: `No` (same as §3)

- Question: `Are you a former employee of <this company>?`
  - Answer: `No` unless the company is in §5b

- Question: `Any pending or completed disciplinary action against you that could affect your employment?`
  - Answer: `No` (Jordan, 2026-11-12)
  - Scope: disciplinary-action questions only. Non-compete and similar agreements have their own row below. Criminal history, background-check authorization and termination questions are NOT stored: the assistant asks you each time.

- Question: `Are you bound by a non-compete, non-solicitation, confidentiality or other agreement that restricts the work you can take?`
  - Answer: `<ASK>`

- Question: `Government employment: have you ever been employed directly by a government or regulator?`
  - Answer: `No` (same as §5b)

- Question: `Do you have a relative (or close personal relationship) working at <this company>, or any affiliation or conflict of interest with it?`
  - Answer: `<ASK>`

- Question: `Willing to relocate?`
  - Answer: `No` (same as §6)

- Question: `What percentage of time are you willing to travel?`
  - Answer: `Up to 10%` (same as §6; a higher figure only with your approval)

- Question: `Do you have experience deploying machine learning models to production?`
  - Answer: `Yes. At Brightfield Health I deployed a gradient-boosted readmission-risk model behind a REST service (Docker, Cloud Run) whose daily scores care coordinators use to prioritize outreach, and I wrote the monitoring checks that watch it for data drift.`

## 9. Accomplishments, Honors, And Specific Projects

- Pipeline performance: `Cut a nightly feature-build job at Brightfield Health from about 3 hours to 40 minutes by rewriting SQL transformations and partitioning tables.`
- Automation: `Automated a manual weekly spreadsheet report at Northwind Analytics, saving the team about five hours a week.`
- Honors and awards:
  - `<ASK>`

## 10. Execution Notes

- If a new form asks a recurring question, save the resolved answer in §8.
- If a portal uses unusual wording for work authorization or demographic questions, add the exact wording and the chosen answer to §8.
- Standard resume filename: `Jordan_Lee_Resume.<ext>`; cover letter: `Jordan_Lee_Cover_Letter.<ext>` (file_prefix in `apply_mod/config.json`).
- Sign-in: Jordan's choices for "Apply/Sign in with LinkedIn" and "Sign in with Google" live in `sign_in` in `apply_mod/config.json`. The assistant never types passwords or codes, and a site's first authorization/consent screen is always Jordan's.
- If a city field is required, fill it. Default city for address fields: `Denver`; for metro-area questions: `Denver metro area`.
- Do not close an application tab before submission or an explicit hand-off to you.
