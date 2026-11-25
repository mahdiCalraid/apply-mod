# Analyze a job posting (Apply mod, phase 1)

You are producing the qualification checklist the Apply pane shows. Follow every step. The spec is `apply_mod/SPEC.md` (§2.1–2.2, §3, §4).

Workspace root: the folder that holds `apply_mod/` (the pane's prompt gives its absolute path). All paths below are relative to it. Identity and the location rule (`location_rule`, `remote_scope`, `home_base`, `nearby_places`, `country`) come from `apply_mod/config.json`; standing answers come from `FORM_INFORMATION.md`; hard blockers come from `AGENT_INSTRUCTIONS.md`.

## 1. Capture the posting

1. Read the URL you were given.
   - **LinkedIn, or any page that needs a login or renders with JavaScript:** open it with Claude in Chrome in your own new tab (`tabs_create_mcp`; pass its explicit `tabId` on every call and never touch another tab), read it with `get_page_text`, then close that tab. One page view. Do not click Easy Apply, do not browse other LinkedIn pages.
   - **Public ATS pages** (Greenhouse, Lever, Ashby, Workable, Workday, company career sites): WebFetch is fine; fall back to Chrome if the text comes back empty.
   - If the posting can't be read (expired, blocked, bot check), stop and tell the user to paste the posting text into the chat. Don't guess its content.
2. Pick the job folder: `_applications/<company>-<role>/`, lowercase kebab-case, short (e.g. `acme-senior-data-engineer`).
3. **Duplicate check** before writing anything:
   - If that folder already has a `checklist.json` for the same URL, tell the user and stop unless they asked to re-analyze.
   - Search `_logs/OPPORTUNITY_PIPELINE.md` and `_applications/` folder names for the same company + role. If it was already submitted, set `job.duplicate_note` (e.g. "Pipeline shows submitted on <date>") and continue.
4. Write `posting.md`:

   ```markdown
   # <Title> — <Company>
   URL: <url>
   Fetched: <ISO timestamp>
   Location: … · Work model: … · Type: … · Compensation: … (only what the posting states)

   ---

   <the full posting text, as read: responsibilities, requirements, preferred, benefits. Keep the original wording. Strip navigation/cookie text.>
   ```

## 2. Load the evidence

Read, in this order:
- `_profile/user_facts.json` — **the user's own answers from earlier checklists** (see `apply_mod/USER_FACTS.md`). Read it first: it is the newest and most authoritative evidence.
- `_profile/MASTER_RESUME.md` (from the summary section down; not the header contact line)
- `_profile/professional_evidence/claim_catalog.json` — optional advanced input (SPEC §4.1; skip it if absent): the `claims` list. Use a claim only if its `application_use` allows it, and respect its `limitations` and `safe_reusable_phrasing`.
- `apply_mod/skill_taxonomy.json` — the canonical skill names and categories for the Skills view (§4).
- `_profile/linkedin.pdf` if it exists.
- `apply_mod/learned/edits.jsonl` if it exists — the user's past corrections; follow their pattern.

## 3. Build the checklist

Extract **every** requirement the posting states — required and preferred — one row each. Split compound lines ("Python and Go", "AWS or GCP") only when the parts would get different statuses. Typically 8–20 rows.

For each row decide `ai_status`:
- `have` — the evidence shows it directly.
- `partial` — the evidence shows something adjacent or a weaker version (different cloud, fewer years, same skill in another domain).
- `missing` — nothing in the evidence supports it.

Be honest, not generous: the user can upgrade a status, and a false ✅ produces a false resume line.

**Use what the user already told you — never make them answer the same thing twice.** For every row, look in `user_facts.json` for a fact about the same or a closely related ask (match on meaning, not wording: "Salesforce or ServiceNow" ≈ "enterprise platforms such as SAP, Oracle…"; "willing to travel 25%" ≈ "up to 30% travel"). When one fits:
- Start `ai_status` from the user's `status` there. Go lower only if this posting clearly asks for more than the fact covers, and say why.
- Cite it as evidence: `{ "source": "user", "ref": "U005", "text": "<short paraphrase of their note or wording>" }`.
- Base `proposed_wording` on their note or wording. Clean up typos and phrasing, but claim no more than they said (a few months on Tableau is not "Tableau expert").
- Say so in `reasoning`, e.g. "You said for Acme (U005): building CRM tools for customer follow-ups."
- Logistics facts (travel, remote/hybrid, relocation, start date) carry over directly when the new ask is within them.
- When a user fact and the claim catalog (or the resume) disagree, the user's newer statement wins; mention the conflict in `reasoning`.

**`note` is the user's field: always write `"note": ""`.** Put your own caveats ("confirm the exact title before submitting") at the end of `reasoning`. Anything in `note` is saved to the user's profile as their words.

For `have` and `partial` rows write `proposed_wording`: one resume bullet in the posting's vocabulary that is **fully supported** by the cited evidence (SPEC §3 rules 1–2). For `partial`, never name the exact missing thing (e.g. don't write "Azure" if only GCP/AWS are evidenced). For `missing`, `proposed_wording` is `null` (rule 3).

**Hard blockers** are the user's: read them from the "Exclusions And Hard Blockers" section of `AGENT_INSTRUCTIONS.md` (never from a fixed list; the user decides, for example, whether clearance, citizenship, defense, religious or other employers are no-gos). Record each one the posting triggers, with its quote, using the closest `type` (`clearance | citizenship | onsite | defense | religious | other`). A location outside the user's scope (below) is always recorded as an `onsite` blocker. If `AGENT_INSTRUCTIONS.md` has no blocker list (missing file, empty section or unfilled placeholders), don't invent one: say in `summary` that no hard blockers are recorded, and ask the user in your reply which kinds of job they never want to apply to (their answer goes into `AGENT_INSTRUCTIONS.md`). Judge work-authorization wording ("authorized to work in <country>", "citizenship required", "no sponsorship") against the user's recorded work authorization in `FORM_INFORMATION.md` §3: it is a blocker only if the user's recorded status does not satisfy it. If the user's work authorization is not recorded, add a blocker of type `other` saying so and let the user answer it (a `question` item); never guess.

**Location scope (the location rule in `apply_mod/config.json`):** a job is in scope only if it satisfies the user's `location_rule`, which is the whole rule in the user's words and always wins. A remote job counts only where `remote_scope` says remote jobs count (e.g. a remote role open only in a region `remote_scope` doesn't cover is out of scope); never assume a country or a remote scope the config doesn't state. On-site or hybrid is in scope when the office satisfies the rule (the `nearby_places` list helps matching around `home_base`, but the rule text decides). If `location_rule` is missing, don't guess a scope: add a blocker of type `other` quoting the posting's location text, with `note` "No location rule recorded; set `location_rule` in `apply_mod/config.json`", and say so in your reply. Set `job.work_model` and `job.location` from the posting. If the job satisfies the rule, there is no location blocker. If it doesn't (an on-site or hybrid office outside the rule with no accepted remote option, or a remote role outside `remote_scope`), add a blocker `type: "onsite"` quoting the location text, and say in `summary` that it is outside the current location scope. If the posting doesn't say where or whether it's remote, set `work_model: "unknown"` and add a blocker of type `other` saying the location couldn't be confirmed. Don't spend the full analysis on an out-of-scope job: write `posting.md` and a short checklist so it shows in the pane with the blocker, then stop.

## 4. Write `checklist.json`

Schema `apply-checklist/1`:

```json
{
  "schema": "apply-checklist/1",
  "job": {
    "id": "<folder name>",
    "company": "…",
    "title": "…",
    "url": "<the URL given>",
    "source": "linkedin | greenhouse | lever | ashby | workable | workday | other",
    "location": "…", "work_model": "remote | hybrid | onsite | unknown",
    "employment_type": "full-time | contract | contract-to-hire | part-time | unknown",
    "compensation": "… or null",
    "duplicate_note": null
  },
  "summary": "2–3 sentences: what the role actually is and the honest overall fit.",
  "blockers": [
    { "type": "clearance | citizenship | onsite | defense | religious | other", "quote": "<exact text from posting>", "note": "…" }
  ],
  "requirements": [
    {
      "id": "R1",
      "requirement": "Short name, e.g. 5+ years production Python",
      "quote": "<exact text from the posting>",
      "weight": "required | preferred",
      "category": "skill | tool | experience | education | domain | soft | logistics",
      "skill": "Canonical skill name from apply_mod/skill_taxonomy.json",
      "skill_category": "That entry's category in the taxonomy",
      "ai_status": "have | partial | missing",
      "status": "<same as ai_status — the pane lets the user change it>",
      "evidence": [ { "source": "resume | claim | linkedin", "ref": "C012 or the resume section, e.g. an employer heading", "text": "short excerpt" } ],
      "reasoning": "One or two sentences, always present. have: which evidence covers it and why that is enough. partial: what is covered and what is not. missing: what you searched (resume, claim catalog, user facts) and that nothing was found.",
      "proposed_wording": "Resume bullet, or null for missing",
      "note": ""
    }
  ],
  "analyzed_at": "<ISO timestamp>"
}
```

Rules the validator enforces:
- every `quote` (requirements and blockers) appears in `posting.md` (case/whitespace-insensitive) — copy it, don't paraphrase;
- `status` values are `have | partial | missing`; `weight` is `required | preferred`;
- `have`/`partial` rows have at least one evidence item and a non-empty `proposed_wording`; `missing` rows have `proposed_wording: null`;
- every `claim` evidence `ref` exists in the claim catalog;
- ids are unique.

Also required for every row (the Skills view uses them; check them yourself, since the validator may not): a non-empty `reasoning`, and a `skill` + `skill_category`.

**Skills (canonical names).** Use the names in `apply_mod/skill_taxonomy.json` so the same skill from different jobs merges into one entry in the pane's Skills view. Choose the skill by what the requirement means, not by keywords: a requirement is judged on its subject (e.g. "bias toward action" is a problem-solving skill, not a tooling one). If no taxonomy entry fits, map it to a new one: `python3 apply_mod/scripts/apply_skill_map.py <map.json>` writes a reviewed `"<job folder>|<requirement id>"` → skill map into the checklists, and a value `"NEW: <skill> | <category>"` adds that entry to the taxonomy. `python3 apply_mod/scripts/classify_skills.py _applications/<folder>` is only a keyword fallback (it fills rows that have no `skill` yet) and is often wrong; check its output.

## 5. Validate, then hand off

Run:

```bash
python3 apply_mod/scripts/validate_checklist.py _applications/<folder>
```

Fix every error and re-run until it prints `OK`. Then reply in chat with: the folder, the counts (e.g. "9 required: 6 ✅ 2 🟡 1 ❌ · 4 preferred: …"), any blockers, and "Review it in the Apply pane." Don't write the resume or cover letter yet — that is phase 2.
