# Job state (`_applications/<id>/state.json`)

The Apply pane reads this file every few seconds and shows the state on the job. Claude writes it at every step change; the pane writes it when the user presses a button.

```json
{
  "schema": "apply-state/1",
  "state": "preparing | ready | approved | in_progress | needs_you | submitted | failed",
  "needs": "What the user must do, in one or two plain sentences — only for needs_you, else null",
  "items": [
    { "id": "q1", "type": "question", "text": "Do you have a relative at Acme?", "options": ["Yes", "No"], "key": "acme-relative", "answer": null },
    { "id": "t1", "type": "task", "text": "In the agent's tab titled '…', tick the 'I acknowledge' boxes.", "done": false }
  ],
  "apply_url": "The application page in use, once known, else null",
  "updated_at": "<ISO timestamp>",
  "history": [ { "at": "<ISO>", "state": "<state>", "note": "<short>" } ]
}
```

| State | Meaning | Who sets it |
|---|---|---|
| (no file) | Analyzed, not yet acted on | — |
| `preparing` | Writing the resume and cover letter | pane (Prepare documents) / Claude |
| `ready` | Documents built and checked | Claude |
| `approved` | The user pressed **Apply** — approval to submit this one application | pane |
| `in_progress` | Claude is filling the application in Chrome | Claude |
| `needs_you` | Paused; `needs` says what to do. The Chrome tab stays open | Claude |
| `submitted` | Confirmed by a confirmation page or email; `receipt.md` written | Claude |
| `failed` | Posting closed, or the site failed 3 times; reason in history | Claude |

Always append to `history`; never rewrite earlier entries. Keep `needs` free of codes, passwords or personal identifiers.

**Open applications.** A job in `approved`, `in_progress` or `needs_you` is open. At most `workflow.max_in_progress` jobs (in `apply_mod/config.json`; default 10) may be open at once: while some wait on the user, the agent keeps working on other approved jobs up to that cap, and starts no new one beyond it.

**One stop, everything listed.** `needs_you` is set once per stop, after everything the agent can fill is filled (`apply_mod/APPLY.md` §0), so `needs` and `items` list every open item of that stop together.

## `items` (the pane's To do tab)

Whenever you set `needs_you`, also write `items`: the same needs, split into the smallest pieces the user can resolve, and replace any items from an earlier stop. The pane shows them; the user answers questions with buttons or text and presses Done on tasks, then presses Resume. On resume, read `items[].answer` / `done` (and `learned/answers.json`) and use them; never ask the same thing again.

- `question`: a fact you don't have. `options` for a closed set (Yes/No, choices), none for free text. Give it a stable `key` (kebab-case, e.g. `drivers-license`, `relocate`) so the same question in other jobs is answered once for all.
- `task`: something only the user can do (password, one-time code, sign-in, a site's first authorization/consent screen, consent/acknowledge tick, CAPTCHA, e-signature, LinkedIn Easy Apply). Uploading files is never a task: it is the agent's job. Name the exact tab (its title) and the control. The user's sign-ins and ticks in their own Chrome windows do NOT reach your tabs: always tell the user which agent tab, by its title, to sign in or tick on ("in the agent's tab titled …"), and leave that tab open until they press Resume.
- Before asking, check `FORM_INFORMATION.md`, `apply_mod/config.json`, `_profile/user_facts.json` and `apply_mod/learned/answers.json`; ask only what none of them answers and cannot be derived from them. When a question is about a choice that belongs to the user (an equal-opportunity answer, a sign-in method, salary, travel), list the options neutrally, in the form's own order, with none pre-selected or marked as recommended. Keep `needs` as a one-line summary.
