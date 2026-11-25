# Tailor the resume and cover letter (Apply mod, phase 2)

You are writing the two documents that get uploaded for one job. The rules are SPEC §3; this file is how to apply them. Work from the workspace root (the folder that holds `apply_mod/`); all paths below are relative to it. The job folder is `_applications/<id>/`. Identity values (name, email, phone, city, links, file prefix) come from `apply_mod/config.json`; never type them from memory.

## 0. Status

Write `_applications/<id>/state.json` (see `apply_mod/STATE.md`) with state `preparing` when you start, if it isn't already.

## 1. Read

- `apply_mod/config.json` — `resume_name`, `preferred_name`, `file_prefix`, `email`, `phone`, `city_state`, `links`, and `documents` (`resume_max_pages`, `letter_max_pages`, `letter_words`, `page_size`; when a key is missing, the defaults are 2 pages, 1 page, 250–400 words and `"Letter"`, which the user can change in `config.json`).
- `_applications/<id>/checklist.json` — **the user's reviewed version**. Use `status` (not `ai_status`), the user's edited `proposed_wording`, and every `note`. The user's word wins over your first guess.
- `_applications/<id>/posting.md`
- `_profile/user_facts.json` — the user's own answers from every past checklist (`apply_mod/USER_FACTS.md`). Treat each as evidence the user vouched for; cite it as `{ "source": "user", "ref": "U###" }` in `tailoring.json`. Use a fact here even when it came from a different job, if it fits this posting.
- `_profile/MASTER_RESUME.md` — the base resume and section order. It is the only source of resume claims. If it carries an old or different email, phone or name, the header still comes from `config.json`.
- `_profile/professional_evidence/claim_catalog.json` if it exists (optional advanced input, SPEC §4.1) — respect each claim's `application_use`, `limitations`, `safe_reusable_phrasing`. Skip claims marked to hold unverified quantitative impact.
- `_profile/linkedin.pdf` if it exists.
- `FORM_INFORMATION.md` §1–2 for the header details (they must agree with `config.json`; if they differ, `config.json` wins for the header and you mention the mismatch in your reply).
- `apply_mod/learned/edits.jsonl` if it exists — how the user corrects you. Follow the pattern.
- If you write a `proposed_wording` back into `checklist.json` (e.g. for a row the user re-rated), set `ai_proposed_wording` to the same text, so the Apply pane doesn't save your words to the profile as the user's. Never write into a row's `note`.
- Layout reference: the most recent submitted application folder's `<file_prefix>_Resume.md` (a folder in `_applications/` whose `state.json` says `submitted`), or, if there is none yet, `apply_mod/templates/MASTER_RESUME.template.md` (layout only; its placeholder content is never used).

## 2. Write `<file_prefix>_Resume.md`

Header, exactly this shape, every value built from `apply_mod/config.json` (`resume_name`, `city_state`, `phone`, `email`, `links`):

```markdown
# <resume_name>
**<Headline matched to this role, true to the evidence>**
<city_state> | <phone> | <email> | [<linkedin, without https://>](<linkedin>) | [<github, without https://>](<github>)
```

Include only the links that are non-empty in `config.json` (`links.linkedin`, `links.github`, `links.website`); leave out any empty one rather than printing a blank. If `FORM_INFORMATION.md` §3 has a non-empty `Resume work-authorization line` (the user's optional wording for the resume), add it as a fourth header line using the user's own wording; if there is none, add no such line and never infer one.

Then the sections in `MASTER_RESUME.md` order (typically PROFESSIONAL SUMMARY, a skills section, EXPERIENCE, EDUCATION, and publications or similar if the master has them; trim to what's relevant). Rules:

1. **✅ have** → put the requirement's `proposed_wording` (as the user left it) into the role it came from, replacing or merging with the matching base bullet. Posting vocabulary, same facts.
2. **🟡 partial** → rewrite a real bullet to surface the adjacent skill, guided by the user's `note`. Never name the exact thing the user lacks.
3. **❌ missing** → nothing about it in the resume. Not in the summary, not in skills, not in a bullet.
4. Every line traces to the base resume, a claim, a user fact, or LinkedIn. No invented employers, dates, titles, metrics, tools, degrees or outcomes. Keep every employer and date exactly as in `MASTER_RESUME.md`.
5. Reorder bullets inside a role so the most relevant come first; drop weak, irrelevant bullets to stay within **`documents.resume_max_pages`** (default 2). Summary: 3–4 lines aimed at this role.
6. Markdown only as in the layout reference: `#`, `##`, `###`, `**bold**`, `*italic*`, `- ` bullets, `---`. One bullet per line.

## 3. Write `<file_prefix>_Cover_Letter.md`

**`documents.letter_words`** words (default 250–400), at most **`documents.letter_max_pages`** page(s) (default 1), **one paragraph per line** (blank line between paragraphs), no markdown headings except an optional first line `# <the name as written in the resume header>` with the contact line under it (built from `config.json` like the resume header).

- Opening: the role and company by name, and the one strongest reason you fit.
- Middle: 2–3 ✅/🟡 requirements tied to concrete evidence (what was built, for whom, result) — no new claims beyond the resume.
- **Gaps:** for ❌ requirements that are important (required ones first), one honest sentence of genuine interest or how the user would ramp up, using the user's `note` when there is one. Never claim familiarity. Skip a gap entirely rather than write filler.
- Logistics if relevant (e.g. the role is on-site or hybrid in a place that fits the location rule in `apply_mod/config.json`; work authorization or sponsorship only if the user's `FORM_INFORMATION.md` says to state it and the posting makes it relevant).
- Close: short, no clichés. Sign with the `preferred_name` from `config.json`.

## 4. Write `tailoring.json`

```json
{
  "schema": "apply-tailoring/1",
  "job_id": "<id>",
  "bullets": [
    {
      "section": "summary | skills | experience:<Employer> | education | publications",
      "text": "<the exact line as it appears in the resume, without the leading '- '>",
      "requirement_ids": ["R1"],
      "sources": [ { "source": "resume | claim | linkedin | user", "ref": "C012, U003, or resume section, e.g. the employer heading as written in MASTER_RESUME.md" } ]
    }
  ],
  "cover_letter_gaps": [ { "requirement_id": "R3", "sentence": "<the sentence used>" } ],
  "tailored_at": "<ISO timestamp>"
}
```

List every summary sentence, skills line and experience bullet you changed or that answers a requirement. `requirement_ids` may be empty for kept lines.

## 5. Check and build

```bash
python3 apply_mod/scripts/validate_tailoring.py _applications/<id>
python3 apply_mod/scripts/build_docs.py _applications/<id>
```

Fix every `ERROR` and re-run until both print `OK` (`build_docs.py` lays the pages out at `documents.page_size` and fails if the resume runs past `documents.resume_max_pages` or the letter past `documents.letter_max_pages` — cut the weakest bullets or sentences). Read each `WARN` and fix it if it's real. Then open the resume PDF with the Read tool and look at it once.

## 6. Hand off

Set `state.json` to `ready` (unless APPLY.md called you — then carry on there). Reply in chat with: which bullets changed for which requirements (short), which gaps the cover letter mentions, page counts, and "Review the documents in the job folder, or press Apply in the pane." Don't open any application page from this file.
