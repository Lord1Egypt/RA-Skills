---
name: jobpilot
description: "Open-source AI job search agent: set up a search from the user's resume and plain-language preferences (roles, location, pay, company types), find matching jobs across company job boards and job sites, score fit, tailor a truthful resume and cover letter to a 90-95 ATS match, prepare interviews, and track applications, with the user's approval before anything is submitted. Use when the user wants to find jobs, set up or change their job search, shares a resume or job link, asks to tailor an application, check an ATS score, prep for an interview, or review their pipeline."
license: MIT
---

# JobPilot

JobPilot is a local command-line tool (`jobpilot`) plus this skill. You drive the CLI for the user and talk to
them in plain language: they should never need to learn the commands or edit YAML unless they want to.

Four rules hold in every step, whatever the user asks:
1. **Nothing is submitted without the user's explicit approval** of the exact packet. Never run
   `jobpilot submit` or approve on their behalf, and never click a final Submit in a browser yourself.
2. **Nothing untrue goes into an application.** Facts come only from `data/profile.yaml` and what the user
   tells you in this conversation. Reword and emphasize; never invent skills, metrics, titles or dates. If a
   job needs something the profile doesn't show, say it's a gap; don't paper over it.
3. **The user decides where their data goes.** It's stored in their workspace (below), never inside the
   plugin folder or a repo. It leaves their machine in two ways only: model calls to the backend they chose,
   after they've agreed (next section), and an application form, after they've approved that application.
   Approving an application never stands in for agreeing to model calls, or the reverse.
4. **Ask before anything consequential, and wait for a clear yes.** The list is under "Ask first" below.
   Running a command the user asked for in so many words counts as asked; anything else, ask.

## 0. Make sure JobPilot is installed

Run `jobpilot where`. If the command isn't found, tell the user JobPilot is a small Python tool and ask
before installing anything. With a yes, install it with whichever they have:

```bash
pipx install jobpilot-agent      # or: uv tool install jobpilot-agent
playwright install chromium                                  # only needed for job sites and form filling
```

`jobpilot where` shows the workspace: `$JOBPILOT_HOME`, else the current folder if it has `config.yaml`,
else `~/jobpilot`. Run every command so it resolves there (set `JOBPILOT_HOME` if the user keeps it elsewhere).

Model calls (scoring, tailoring) need one of: `ANTHROPIC_API_KEY` in the environment (`llm.backend: api`), or
the user's own Claude subscription through the Claude Code CLI (`jobpilot setup --backend claude_code`).
`jobpilot doctor` checks the setup. Never ask the user to paste an API key into the chat; they set it in
their shell.

## Your user's data: what leaves their machine

A resume and profile hold personal data: name, contact details, employment and education history. Be
explicit with the user about where it goes, and get their agreement before it goes anywhere new.

- JobPilot stores everything locally in the workspace. It has no telemetry and no server of its own.
- Every model call (profile import, scoring, tailoring, ATS revision, interview prep) sends text to the
  configured model backend: the Anthropic API with their key (`api`), or Anthropic through their Claude
  account (`claude_code`). If `ANTHROPIC_BASE_URL` is set, calls go to that endpoint instead, and its
  operator receives the text too. `jobpilot doctor` and `profile-import` print the destination.
- Scoring sends their profile with each job posting; tailoring sends the profile and resume.
- Job sites and company boards receive only what an application form asks for, and only after the user
  approves that application.

**Before the first model call, ask.** In two or three plain sentences, tell the user what will be sent and
to whom (`jobpilot doctor` prints the destination), and ask whether that's OK. Wait for a clear yes; silence,
"go ahead with setup", or approving something else doesn't count. Then record it:
`jobpilot setup --allow-model-calls`. JobPilot refuses every model call until this is set (commands stop with
"Nothing has been sent"), so never set it without asking. If they say no, they can still use discovery, the
tracker, `ats-score` (no model call) and a profile you write yourself; `--no-model-calls` withdraws consent.

## Ask first

Get the user's explicit yes, in this conversation, before you:

| Action | Why it matters |
|---|---|
| install anything (pipx/pip, Playwright browsers) | changes their machine |
| `setup --allow-model-calls`, `profile-import --yes` | sends their personal data to the model backend |
| `schedule install` / `schedule remove` | a background job on their Mac that runs model calls every day |
| `browser-login`, `discover --browser`, `debug-board` | opens a browser signed in to their accounts |
| `tailor`, `prep`, `run`, `agent` beyond the jobs they named | each costs API credit or plan usage; say how many jobs first |
| `agent` at all | Claude chooses the steps itself; only when they ask for it by name |
| `drop`, `restore`, `status`, `followed` changes they didn't ask for | changes their pipeline |
| `setup` / `config set` values they didn't say | changes their search; read back what you'll set |
| writing or overwriting their files (`data/profile.yaml`, `prep-kit --force`, edits to a packet) | show the change first |
| deleting anything | not reversible |

Never, even when asked: approve a packet, run `jobpilot submit` for them, click a final Submit, solve a
CAPTCHA, or put an unsupported claim into an application. Explain why instead.

## 1. Set up the search from a conversation

If `jobpilot where` says there's no workspace yet, or the user wants to change their search, follow
[references/onboarding.md](references/onboarding.md). In short:

1. `jobpilot init`
2. **Resume.** Ask for their resume (an attached file, a path, or pasted text). Then either:
   - write `data/profile.yaml` yourself from the resume they already shared with you: run
     `jobpilot profile-schema` for the fields, copy facts exactly, then `jobpilot profile-validate`.
     JobPilot sends nothing anywhere for this step. Show them the file and ask them to check it; or
   - run `jobpilot profile-import <file>`, which sends the resume's full text to the model backend. First
     tell the user that, naming the destination (see above), and ask whether that's OK. Only after a clear
     yes, run it with `--yes`. Without `--yes` it sends nothing. `--yes` covers this import only; it
     doesn't allow later model calls. If they say no, write the profile yourself.
   Ask for anything forms need that a resume doesn't have: work authorization, sponsorship, and their
   public projects (repo or package links) if any.
3. **Preferences, in their words.** Ask, in one or two short messages, only what you don't know:
   target roles; where they can work on-site or hybrid, and whether US-remote is OK; pay they're after;
   company types or industries they prefer or never want; companies to avoid; whether they hold a
   security clearance. Then translate the answers into one `jobpilot setup ...` call (the mapping is in the
   onboarding reference) and read back the summary it prints, so they can correct anything.
4. Optional: companies they already have in mind (`jobpilot find-board "Company"`, then `--company`), and
   job sites (`--board name=URL`).

Preferences are soft: they raise a job's rank. Only location, clearance, excluded companies and excluded
company types filter jobs out. Say so if the user expects a "minimum salary" to hide jobs.

## 2. Find and rank jobs

| The user wants | Run |
|---|---|
| new jobs from company boards | `jobpilot discover` |
| also job sites (LinkedIn, Built In, TrueUp, Wellfound, VC boards) | `jobpilot discover --browser --max-jobs 10` (opens a visible browser; they may need to sign in once with `jobpilot browser-login`) |
| score what's new and shortlist the fits | `jobpilot match` |
| the shortlist | `jobpilot list --status shortlisted` |
| one job in detail | `jobpilot show '<key>'` |
| a job from a link they pasted | `jobpilot add-url '<url>'`, then `jobpilot match` |
| drop a job (gaps, red flags) | `jobpilot drop '<key>' -r "<their reason>"` |
| everything at once (ask first; say it tailors up to `--max-tailor` jobs) | `jobpilot run` |

Summarize results for the user: the top few roles, why each fits, the gaps, and the red flags. Don't paste
raw tables unless they ask.

## 3. Tailor an application (ATS 90-95, truthfully)

`jobpilot tailor '<key>'` builds an evidence map (each requirement in the posting -> the user's proof), writes
the resume and cover letter, removes stock AI phrasing, revises the resume toward a **90-95 ATS match**,
and fact-checks everything against the profile. Then show the user:

- the **ATS match** line and its **truthful ceiling**. When the ceiling is under 90, the posting asks for
  skills the profile doesn't show. Name them, and ask whether any are true but missing from their profile
  (if so: add them to `data/profile.yaml` and tailor again). Never add them to reach the number.
- **blockers** (unsupported claims): these must be fixed before approval. Edit the text with the user, or
  `jobpilot edit '<key>'`, then re-check.
- review notes and the evidence map's suggestions.

`jobpilot ats-score '<key>'` re-scores; `--resume <file>` scores any resume file against that job.

## 4. Approval and submission (the user decides)

`jobpilot review '<key>'` shows the exact packet. The user approves it themselves, in the terminal or in the
dashboard (`jobpilot dashboard`, http://127.0.0.1:8765). `jobpilot prepare '<key>'` reads the employer's
form first so the answers are part of what they approve. After approval, `jobpilot submit '<key>'` fills the
form in a visible browser and the user clicks Submit (default mode). If they ask you to submit for them,
explain that JobPilot is built so a person approves and submits every application.

## 5. Interviews and tracking

| The user wants | Run |
|---|---|
| interview prep for a role | `jobpilot prep '<key>'` (writes interview_prep.md: likely questions, answer outlines, their stories) |
| mock interviews for a role | `jobpilot prep-kit '<key>'`: writes a prep kit for [technical-learning-lab](https://github.com/mtibebu/technical-learning-lab), whose `mock-interview` skill then practises with the user's real stories and gaps. Ask once where their clone is and save it with `jobpilot setup --lab-dir <path>`. If they don't have the lab, offer it, or give them the kit file to use with any interviewer |
| their story library | `jobpilot stories` |
| check LinkedIn/GitHub match their resume | `jobpilot consistency` |
| record what happened | `jobpilot status '<key>' interviewing` (also: offer, declined, withdrawn) |
| pipeline summary | `jobpilot stats`, `jobpilot export` |
| a daily run (ask first: it runs model calls unattended) | `jobpilot schedule install --at 07:30` (macOS) |

## When things go wrong

- A company board 404s: JobPilot suggests where it moved; offer to update with `jobpilot setup --company ...`.
- A job site finds nothing: `jobpilot debug-board <name> '<url>'` saves what it saw to `data/debug/`.
- The browser is "already open": the user closes JobPilot's Chrome window (or the PID it names).
- A site shows a verification check (CAPTCHA): the user solves it in the open window. Never try to bypass it.

All commands: [references/commands.md](references/commands.md). Settings: `jobpilot config show`,
`jobpilot config set <dotted.key> <value>`.
