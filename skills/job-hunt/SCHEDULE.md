# Running cycles on a schedule (optional)

Nothing runs on a timer unless the user asks for it. Every option below is persistent configuration on the user's computer or account, so: describe it, ask, and install only after a clear yes from the user in chat. Record what was installed, with the date and the user's words, in `jobhunt/config/schedule.json` (for example `{"installed": [{"what": "launchd discovery every 6 h", "on": "<date>", "approved_words": "<quote>", "remove_with": "bash jobhunt/schedule/install_launchd.sh uninstall"}]}`), and remove it the same way when the user asks.

## 1. Headless discovery (no Claude, no browser)

Only fills the job bank from the scripted sources; never applies to anything.

- **macOS:** `bash jobhunt/schedule/install_launchd.sh install 6` runs `discover.py --window day --quiet` every 6 hours while the computer is on. `bash jobhunt/schedule/install_launchd.sh status` / `... uninstall` check or remove it (always run it with `bash`: the copy in the workspace may have lost its execute bit). Logs: `_jobbank/logs/`.
- **Linux:** `bash jobhunt/schedule/install_launchd.sh cron 6` prints a crontab line; the user adds it with `crontab -e` (or asks you to, after a yes).
- **Windows:** describe Task Scheduler running the same command from the workspace; let the user set it up.

## 2. A Claude cycle on a schedule

A scheduled task in the Claude app (or a scheduled cloud agent where the user has one) runs this skill at fixed times the user picks, with a prompt such as "Run one job-hunt cycle (/job-hunt): sync, discover, triage, apply only within the standing approval, learn, and send me the digest." It needs the browser extension connected and the computer awake. Without a standing approval (`jobhunt/config/approval.json`) a cycle prepares documents but stops before any submission and asks for the batch, so a schedule is safe to install before the user decides about automatic submission.

## 3. In this session

`/loop /job-hunt next cycle` (self-paced) for a long working session at the computer. It stops when the session ends; no installation needed, but still only when the user asks.

## Every scheduled cycle

- Starts with `python3 jobhunt/bank.py sync-history`; ends with `python3 jobhunt/bank.py export` and one digest (new jobs, applied with links, waiting on the user, the main skips).
- Uses `--window day` when the previous run (`_jobbank/state.json` `last_run`) was under 36 hours ago, else `week`.
- Never runs two cycles at once: `discover.py` holds `_jobbank/.discover.lock`. If a cycle finds an application `in_progress`, it resumes that job before starting new ones.
- All the rules in SKILL.md apply unchanged: the budget, the in-progress cap, and every stop that belongs to the user.
