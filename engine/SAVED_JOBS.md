# Saved-jobs sweep (Apply mod, second level)

An optional tool, run only when the user asks for it (for example "go through my saved jobs"); it is never started on its own and is not a standing instruction. It goes through the jobs the user saved on LinkedIn: a job that is still available gets a checklist in the Apply pane (ANALYZE), and a closed one may be removed from the saved list, as `workflow.saved_jobs_remove_closed` in `apply_mod/config.json` allows (§3). Before starting, confirm the scope with the user once (all saved jobs, or which ones). Running the sweep doesn't approve any application: each job still waits for its own Apply press, unless the user grants a batch approval for this sweep (SPEC "Batch approval").

Workspace root: the folder that holds `apply_mod/`; all paths are relative to it. Use the user's signed-in Chrome profile (`list_connected_browsers`, then `select_browser` for the profile named by `chrome_profile_hint` in `apply_mod/config.json`, or the profile the user says is signed in to LinkedIn; if it is unclear which one, ask). Work in **your own new tab** (`tabs_create_mcp`), pass its explicit `tabId` on every call, and never touch another tab. The user's own sign-ins in their Chrome windows do not reach the agent's tabs: if LinkedIn asks for a login, tell the user which agent tab (by its title) to sign in on, leave that tab open, and wait; never type a password or code.

**Pace.** Behave like a person reading their own list: one page at a time in your tab, a few seconds between page loads, no background or scripted bulk fetching of LinkedIn pages (no `fetch` loops from the page, no parallel requests). If LinkedIn shows a bot check, a rate-limit notice or a login wall, stop the sweep and tell the user; never solve a CAPTCHA.

## 1. Read the list
1. Open `https://www.linkedin.com/my-items/saved-jobs/` (it redirects to the Job tracker, "Saved" tab). The tab shows the total ("Saved · N").
2. The list is paginated (10 per page, buttons `1 2 3 Next`) and its order can change between loads, so collect job ids from every page with the `Next` button until the count matches, and de-duplicate by id (`/jobs/view/<id>`).
3. The tracker row has title, company, location and posted age. "Easy Apply" jobs show an Easy Apply button; others show Apply (company site).

## 2. Is it still available?
Open each job page (`https://www.linkedin.com/jobs/view/<id>/`) in your own tab, one at a time at the pace above, and read it with `get_page_text`. A job is **closed** if the page says "Not currently accepting applications" or "No longer accepting applications". Keep your notes small and don't record query strings.

LinkedIn can still show a job as open after the company has closed it (for example when the company closed the role on its own site), so "open" means "LinkedIn accepts applications", not a guarantee.

## 3. Closed jobs: the saved list
Only for jobs found closed. What happens depends on `workflow.saved_jobs_remove_closed` in `apply_mod/config.json`:
- `"ask"` (the default, also when the key is missing): list the closed jobs (title, company, id) to the user and remove nothing until the user confirms that list, or the part of it they name.
- `"yes"`: remove them.
- `"no"`: leave them on the saved list and just report them.

To remove one: open the row's "…" menu in the Job tracker and choose the unsave/remove option, then check the count dropped. Say how many were removed and which.

## 4. Open jobs: scope, then start
- **Location scope first** (see `ANALYZE.md`): the job must satisfy `location_rule` in `apply_mod/config.json` (a remote job only where `remote_scope` allows). Anything else is skipped and left on the saved list, not analyzed and not deleted.
- **Hard blockers** (from `AGENT_INSTRUCTIONS.md`): ANALYZE records them; the job stays on the saved list.
- **Start** = run `ANALYZE.md` on the job URL so a checklist appears in the Apply pane. Starting never submits: the user presses Apply per job (SPEC §2.4), unless a recorded batch approval for this sweep covers it.
- LinkedIn **Easy Apply** jobs are analyzed like any other, but APPLY.md stops at `needs_you` with the answers prepared (SPEC §11.4); Easy Apply is not automated.
- Skip jobs already in `_applications/` or the pipeline log as submitted.

## 5. Report
One table: job, company, location/model, in scope?, status (closed and removed / closed and kept / closed, awaiting your confirmation / skipped out of scope / analyzed / Easy Apply). Include totals.
