# User facts: the profile learns from the Apply pane

`_profile/user_facts.json` holds everything the user has told the system through checklist edits. It exists so the user never has to give the same answer twice: an edit made for one job is evidence for every later job.

## How it gets written

The Apply pane writes it. It never asks Claude to do it. A row becomes a fact as soon as the user does any of these:

- changes the status (❌/🟡/✅) away from Claude's `ai_status`;
- writes a note (`note` is the user's field only: Claude always leaves it empty);
- edits Claude's resume wording.

Saves happen on every change: on a status pick, on pressing save, and within a few seconds of typing. A fact keeps its id (`U001`, `U002`, …) and is updated in place when the user edits that row again. It is matched by job plus the posting quote, so a re-analysis doesn't duplicate it. If the user puts a row back to Claude's answer (same status, empty note, original wording), the pane removes that fact.

`apply_mod/scripts/sync_user_facts.py [job folder …]` does the same sync from the command line (add or update only, never delete). Use it for a backfill, or after a checklist was edited outside the pane.

## Schema `apply-user-facts/1`

```json
{
  "schema": "apply-user-facts/1",
  "about": "…",
  "facts": [
    {
      "id": "U005",
      "job": "acme-solutions-engineer",
      "company": "Acme", "title": "Solutions Engineer",
      "requirement_id": "R12",
      "requirement": "SAP, Oracle, ServiceNow or similar enterprise platforms",
      "quote": "<the posting text the row was about>",
      "category": "tool", "weight": "preferred",
      "ai_status": "missing", "status": "partial",
      "note": "<the user's words, verbatim>",
      "wording": "<the user's edited resume line, or null>",
      "updated_at": "<ISO>"
    }
  ]
}
```

## How it gets used

- **ANALYZE:** reads it first. For each new requirement it looks for a fact about the same ask, starts from the user's status, cites it as evidence (`source: "user"`, `ref: "U005"`) and says so in `reasoning`.
- **TAILOR:** uses the facts as user-vouched evidence for resume lines and cover-letter gaps, citing `user` sources in `tailoring.json`.
- **APPLY:** for logistics answers (travel, remote, start date), a newer user fact beats `FORM_INFORMATION.md`.
- The validators accept `source: "user"` only when the id exists in this file.

Notes are kept verbatim, typos included. Claude cleans up the wording when it uses them and never claims more than the note says. Don't put passwords, codes, IDs, SSN or bank details in a note: it is saved to the profile.
