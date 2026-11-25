# Apply: a job-application assistant for Claude Code

Apply is a Claude Code plugin (a mod with a side pane). You give it job URLs. For each one, Claude:

1. reads the posting and checks it against **your real profile**,
2. shows an editable qualification checklist,
3. writes a tailored resume and cover letter,
4. opens the application in **your own Chrome** and fills it in,
5. tells you exactly which steps only you can do.

A **To do** tab collects every question and task across all your open applications, so you answer each one once, in one place.

It is built around honesty and your control:

- It **never invents** experience. Skills you have are reworded to match the job. Skills you partly have are worded carefully. Gaps stay out of the resume and are mentioned honestly in the cover letter.
- It **never** types your passwords or one-time codes, solves CAPTCHAs, ticks consent / terms / acknowledgement boxes, signs anything, or enters government ID, tax, bank or card numbers or your date of birth. These show up as tasks for you.
- It never picks an answer that is yours to give (equal-opportunity questions, salary, travel, sign-in method, AI-screening consent). It uses what you wrote during setup, or it asks you.
- LinkedIn **Easy Apply** is not automated, because LinkedIn's terms prohibit it. Claude prepares the documents and answers, and you submit them on LinkedIn.
- An application counts as submitted only with visible proof: a confirmation page or a confirmation email.
- Corrections you make in the pane (statuses, notes, wording, answers) are **saved to your profile** and reused on later jobs.

> You apply in your own name. Give it only true information and review what it submits. Some sites restrict automated use; you are responsible for following each site's terms.

## Requirements

- **Claude Code** (terminal or desktop app), a version that supports plugins with mods (hooks modules and side panes). If the Apply pane never appears, update Claude Code and make sure mods are allowed in your settings.
- The **Claude in Chrome** extension, installed in Chrome and connected to Claude Code.
- **Python 3** (3.9 or newer) for the validators, the document builder and the notifier.
- **Google Chrome, Chromium or Microsoft Edge** installed. The document builder uses it to print PDFs.
- **Recommended:** be signed in to your own LinkedIn in that Chrome. Most postings are found there.
- **Optional:** a **Gmail connector** in Claude, so Claude can open email-verification links and find confirmation emails. Without it, those steps wait for you.
- macOS, Linux or Windows. macOS has the most testing.

## Install

The repository is `mahdiCalraid/apply-mod`. It is **private**. You can only install it if:

1. the owner has invited your GitHub account as a collaborator and you accepted the invite, and
2. git on your machine can reach GitHub with your credentials. Either run `gh auth login` and then `gh auth setup-git`, or set up an SSH key for GitHub.

Then choose one of these ways to install.

**(a) In a Claude Code session (terminal):**

```
/plugin marketplace add mahdiCalraid/apply-mod
/plugin install apply@apply-mod
```

The marketplace is called `apply-mod` and the plugin is called `apply`. Or use the single-line form, which adds the marketplace if it is missing:

```
/plugin install apply --marketplace mahdiCalraid/apply-mod
```

**(b) From your shell:**

```
claude plugin marketplace add mahdiCalraid/apply-mod
claude plugin install apply@apply-mod
```

To set the workspace folder in the same step, add `--config workspace=/absolute/path/to/your/job-search` to the install command.

**(c) In the desktop app:** click **+** next to the prompt box, choose **Plugins**, then **Add marketplace** and enter `mahdiCalraid/apply-mod`. Then click **Add plugin** and choose **apply**.

**(d) From a local clone** (useful if GitHub access from Claude Code is awkward):

```
git clone https://github.com/mahdiCalraid/apply-mod.git
claude plugin marketplace add /path/to/apply-mod
claude plugin install apply@apply-mod
```

**(e) Give Claude the address.** Paste the repository URL into a Claude Code session and say "install this plugin". Claude follows [`CLAUDE.md`](CLAUDE.md): it checks the prerequisites, asks before running the install commands, asks you for a workspace folder, and tells you what to do next.

**Workspace folder.** The plugin has one option, `workspace`: the absolute path of the folder that will hold your profile, applications and logs. Claude Code asks for it on install. You can change it later through `/plugin` (manage the `apply` plugin, configure) or `claude plugin configure apply@apply-mod`. If it is left empty, the plugin uses the folder you start Claude Code in. Pick a folder you own and back up, and keep it out of any public repository.

Restart Claude Code (or start a new session) after installing. The **Apply** pane opens beside the chat.

## First run: `/apply setup`

Run `/apply setup`, or press **Set up now** in the pane. The plugin copies its instruction files and scripts into `<workspace>/apply_mod/`, and Claude then:

1. checks the prerequisites (Chrome extension, LinkedIn sign-in, Gmail connector, Python, Chrome for PDFs) and tells you what is missing;
2. interviews you in small batches: contact details, links, where you will and won't work, work authorization, pay and start date, employers you have worked for, conduct questions, how you want to answer equal-opportunity questions, the roles you want, hard blockers, and whether it may use "Sign in with Google / LinkedIn" buttons;
3. builds `_profile/MASTER_RESUME.md` from your real resume, without adding anything, and asks about any gaps;
4. writes your private workspace files (`apply_mod/config.json`, `FORM_INFORMATION.md`, `AGENT_INSTRUCTIONS.md`) and asks you to check them;
5. runs a short self-test and, if you like, analyzes one real posting as a dry run. Nothing is submitted.

## Everyday use

- `/apply <job url>`: analyze one posting. Its checklist appears in the pane: ✅ have it, 🟡 kind of have it, ❌ don't have it, each with evidence from your resume. Change any status, edit the wording or add a note.
- **Prepare documents**, then **Apply**, for each job you want. Pressing Apply approves that one application, and nothing else.
- The pane has three tabs:
  - **To do:** every question and every user-only task, grouped by job. Each has an answer box or a Done button, plus **Open page in Chrome** and **Done — resume**.
  - **Skills:** requirements from all your jobs merged under shared skill names, with evidence and reasons, the job count and whether it is required. One answer here applies to every job listed.
  - **Jobs:** every job with its state (analyzed, writing documents, documents ready, applying, needs you, submitted, failed) and its buttons.
- `/apply update`: refresh the instruction files, scripts and shipped platform tips from the plugin. Your config, answers, edits, platform notes and skill list are never overwritten.
- `/apply` with no argument opens the pane.

A typical session: paste several job URLs, review the Skills tab once, press Apply on the jobs you want, then work through the To do tab. Claude keeps working on other approved jobs while one waits for you, up to `workflow.max_in_progress` open at once (default 10). When a job needs you, it alerts you with a banner or a sound (`workflow.notify` in your config).

**Open page in Chrome.** On macOS this button brings forward the Chrome tab that already has that application open, so you land on the agent's tab. If no tab matches, it opens the URL in Chrome. On Linux and Windows it opens the URL in your default browser.

## Optional: automatic job discovery

The plugin also includes an optional job-hunt kit: the `job-hunt` skill and the `jobhunt/` folder, which `/apply setup` copies into your workspace. It searches sources you configure (job-board and ATS feeds, LinkedIn job cards, job-alert emails if Gmail is connected) and collects new postings into a job bank. It scores them against your own targeting rules and can feed the good ones into `/apply`. Its settings live in `<workspace>/jobhunt/config/` and are yours. By default it asks before every submission. You can give it a standing approval with your own limits, in chat, and change or withdraw it at any time. If you don't need discovery, ignore it.

## Tips from real use

- **Sign in, tick consent boxes and type codes inside the agent's own Chrome tab.** The To do task names the tab by its title, and Open page in Chrome takes you there. Sign-ins and ticks in your other Chrome windows are not visible to the agent.
- Keep each portal's tab open until the application is submitted.
- Password portals usually need one account per company. Claude fills in everything except the password, then stops and asks you.
- Standing answers (employers you have worked for, travel, start date, equal-opportunity answers) live in `FORM_INFORMATION.md`, so you answer each question once.

## Privacy

Your profile, answers and applications stay in your workspace folder on your machine. Claude sends them only to the application forms you approve. This repository contains no personal data, and `.gitignore` keeps a real workspace out of it. The only part meant to be shared back is the platform tips in `engine/learned/sites.json`, which hold technical notes about application sites and nothing about you. See [`docs/PRIVACY.md`](docs/PRIVACY.md).

## Limitations

- Tuned for English-language job sites and application forms.
- LinkedIn Easy Apply is always left to you.
- Some sites block or restrict automation: bot checks, CAPTCHAs, cross-origin form frames. These become tasks for you or a failed job with documents ready.
- Application sites change often. Platform tips can go stale, and Claude re-checks each page instead of trusting old notes.
- Claude can make mistakes on forms. Review the To do items and the receipts.

## What's in this repository

- `.claude-plugin/`: the plugin and marketplace manifests.
- `hooks/`, `types/`, `tests/`: the mod (the pane, the `/apply` commands, state handling).
- `engine/`: the instruction files Claude follows (`ANALYZE`, `TAILOR`, `APPLY`, `STATE`, `SETUP`, `CONFIG`, ...), the skill taxonomy, the scripts, and the shipped platform tips. `/apply setup` copies them into your workspace.
- `templates/`: starting points for your profile files.
- `skills/`, `jobhunt/`: optional job discovery.
- `examples/demo-workspace/`: a fully fictional example workspace.
- `docs/`: [architecture](docs/ARCHITECTURE.md) and [privacy](docs/PRIVACY.md).
- [`CLAUDE.md`](CLAUDE.md): instructions for a Claude agent asked to install this plugin, and notes for contributors.

## License

MIT. See [LICENSE](LICENSE).
