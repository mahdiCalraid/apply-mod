# Instructions for Claude

This repository is **Apply**, a Claude Code plugin (a mod with a side pane) that helps one person apply to jobs. It contains no personal data, and it must stay that way.

## If you were given this repository's address and asked to install it

Install it for the user you are talking to. Work through these steps in order, and tell the user what each step does before you run it.

### 1. Check the prerequisites

Report the results as one short list: what is OK, what is missing, and how to fix each missing item.

- **Claude Code CLI:** `claude --version` works. If the CLI is not on the PATH (for example, inside the desktop app), use the `/plugin` commands or the desktop app's **+ > Plugins** menu instead (step 2).
- **Access to the private repository** `mahdiCalraid/apply-mod`:
  - The user's GitHub account must be invited as a collaborator, and the user must have accepted the invite.
  - git must be able to authenticate. Check with `git ls-remote https://github.com/mahdiCalraid/apply-mod.git` (or `gh repo view mahdiCalraid/apply-mod`).
  - If the check fails, ask the user to run `gh auth login` and then `gh auth setup-git`, or to set up an SSH key for GitHub. Never ask for, type or store their GitHub password or token yourself.
- **Claude in Chrome extension:** connected (try the Chrome tools, for example `tabs_context_mcp`). If it is missing, tell the user to install it from the Chrome Web Store and connect it. Installing the plugin works without it, but applying does not.
- **Python 3** (3.9 or newer): `python3 --version`.
- **Chrome, Chromium or Edge** installed (the document builder needs one to print PDFs).
- **Optional:** the user is signed in to LinkedIn in that Chrome, and a Gmail connector is available. `/apply setup` checks both again later.

### 2. Install (only after the user says yes)

Show the user the exact commands, and run them only after the user approves:

```
claude plugin marketplace add mahdiCalraid/apply-mod
claude plugin install apply@apply-mod
```

The marketplace is named `apply-mod` and the plugin is named `apply`.

Equivalent forms:
- Inside a Claude Code session: `/plugin marketplace add mahdiCalraid/apply-mod` then `/plugin install apply@apply-mod`, or the single line `/plugin install apply --marketplace mahdiCalraid/apply-mod`.
- From a local clone: `claude plugin marketplace add /absolute/path/to/apply-mod`, then the same install command.
- In the desktop app, the user can click **+ > Plugins > Add marketplace**, then **Add plugin**.

If the marketplace add fails with an authentication or "not found" error, the cause is almost always repository access (step 1). Do not try other people's forks or mirrors.

### 3. Set the workspace folder

Ask the user where their job-search workspace should live. It must be an **absolute path** to a folder they own and back up (for example `~/Documents/job-search`, expanded to the full path). It must not be inside this plugin's repository, and it must not be in any public repository.

Set it as the plugin's `workspace` option in one of these ways:

- at install time: `claude plugin install apply@apply-mod --config workspace=<absolute path>`;
- afterwards: `claude plugin configure apply@apply-mod` (shows the options), or `echo '{"workspace":"<absolute path>"}' | claude plugin configure apply@apply-mod --values-stdin`;
- interactively: `/plugin`, then manage the `apply` plugin and configure its options;
- in settings: the `pluginConfigs` entry for `apply@apply-mod`, under `options.workspace`.

If the option is left empty, the plugin uses the folder Claude Code was started in.

### 4. Hand over

Tell the user to:

1. restart Claude Code (or start a new session) so the Apply pane loads;
2. run `/apply setup`.

Setup asks the user for their own details in small batches and builds their workspace from their own resume. Do not start the interview yourself before `/apply setup` copies the engine files. Point the user to `README.md` for everyday use.

### Rules while installing

- **Never copy anyone else's personal data.** This repository holds only fictional examples (`examples/demo-workspace/`: Alex Rivera, Jordan Lee, Acme, example.com, 555 numbers). Never put those values in the user's files.
  - If you can see other workspaces or profiles on this machine, do not read or reuse them, unless the user says they are the user's own.
  - Every fact in the user's workspace must come from the user.
- Do not change the user's Claude Code permission mode, hooks or safety settings beyond installing and configuring this plugin.
- Do not commit or push anything to this repository on the user's behalf.

## For contributors

- **Never commit a real workspace.** `apply_mod/config.json`, `apply_mod/learned/answers.json`, `apply_mod/learned/edits.jsonl`, `_profile/`, `_applications/`, `_logs/`, `FORM_INFORMATION.md`, `AGENT_INSTRUCTIONS.md` and `jobhunt/config/*.json` (other than `*.example.json`) belong to one person. `.gitignore` excludes them; keep it that way.
- **Engine files are person-agnostic.** Follow `engine/CONFIG.md`: no names, employers, schools, places, preferences or role focus of any real person. Refer to a config key or a workspace file instead. Examples must be fictional.
- **Platform tips** (`engine/learned/sites.json`) are keyed by platform, not by employer. Before adding a tip, strip:
  - company names, job or requisition ids, people, dates, email addresses and phone numbers;
  - anything that encodes one person's answers (EEO choices, country, location, name variants). Describe the options a form offers, not the option someone chose.

  Validate with `python3 -m json.tool engine/learned/sites.json`.
- Never add automation of LinkedIn Easy Apply, password entry, CAPTCHA solving, consent ticking or e-signing. These are fixed safety rules, not preferences.
- Before sending changes, run:

  ```
  claude plugin validate .
  claude plugin test .
  ```

  If you changed `engine/scripts/` or `jobhunt/`, also run the tests that cover them.
