# Onboarding: from a conversation to a working search

Goal: the user shares a resume and answers a few questions in plain language; you turn that into
`data/profile.yaml` and settings, then read the result back for them to confirm. Keep it to two or three
messages from them. Don't ask what you can already see in their resume or earlier messages.

## 1. Workspace

```bash
jobpilot where       # shows the workspace folder
jobpilot init        # creates config.yaml and data/ there (safe to run again)
```

## 2. The profile (their facts)

`data/profile.yaml` is the only source tailoring may draw on, so it must be accurate and complete.

**Option A: JobPilot reads the resume.** This sends the resume's full text (name, contact details,
employment and education history) to the configured model backend: the Anthropic API with the user's key,
or Anthropic through their Claude account, or whatever endpoint `ANTHROPIC_BASE_URL` points to (and so its
operator). Before running it:

1. Tell the user, in one or two sentences, that their resume will be sent there and why (to extract the
   profile). `jobpilot doctor` prints the destination if you need it.
2. Ask whether that's OK, and wait for a clear yes. Don't treat silence or "go ahead with setup" as consent.
3. Only then run (`--yes` covers this import only; later model calls still need section 4):

```bash
jobpilot profile-import /path/to/resume.pdf --yes        # .pdf, .docx, .md, .txt; several files merge
```

Without `--yes`, the command prints the destination and sends nothing. If the user declines, use Option B.

**Option B: you write it** (JobPilot sends nothing; works with no API key):

1. `jobpilot profile-schema` prints the fields.
2. Read the resume they attached or pasted. Copy facts exactly: titles, employers, dates, bullets, numbers,
   skills, degrees, certifications, publications. Don't round numbers up, merge roles, or add skills the
   resume doesn't name.
3. Write `data/profile.yaml` in the workspace, then run `jobpilot profile-validate`.

Either way, then ask for what a resume doesn't carry and forms need:
- `work_authorization` (their words, e.g. "Yes, authorized to work in the US") and `needs_sponsorship` (true/false).
  Never infer these from a name, school or employer: ask.
- Public projects with links (GitHub repo, package): add them under `projects:` with only what the repo shows.
- Optional `standard_answers` for common form questions (notice period, how they heard about the role).

Show a short summary ("12 years, 3 roles, 24 skills, 2 projects") and ask them to skim the file.

## 3. Their preferences, in plain words -> `jobpilot setup`

Ask only what's missing. Then make ONE `jobpilot setup` call with every answer:

| They say | Option |
|---|---|
| "ML engineer or solutions architect roles" | `--role "Machine Learning Engineer" --role "Solutions Architect"` (use common job-title wording) |
| "I'm in Austin, can commute to Round Rock" | `--area "Austin, TX" --area "Round Rock, TX"` (Town, ST) |
| "Remote is fine" / "no remote" | `--remote` / `--no-remote` |
| "Remote but only within Texas" | `--no-remote --home-state TX` |
| "At least $180K" | `--min-base 180000` (a preference: raises rank, doesn't hide jobs) |
| "Equity matters" | `--rsus` |
| "Prefer AI startups and big tech" | `--prefer-type ai_startup --prefer-type big_tech` |
| "No consulting firms / agencies" | `--avoid-type consulting` (hard exclusion) |
| "Healthcare or fintech" | `--industry healthcare --industry finance` |
| "Never show me Acme" | `--exclude-company "Acme"` |
| "Skip anything mentioning on-call" | `--exclude-keyword "on-call"` |
| "I have a Secret clearance" | `--clearance secret` (none, public_trust, secret, top_secret, ts_sci) |
| "Use my Claude subscription" | `--backend claude_code` (needs Claude Code installed and signed in) |
| "Watch Stripe's openings" | `jobpilot find-board "Stripe"`, then `--company "Stripe:greenhouse:stripe"` |
| "Also search Techstars' job board" | `--board "techstars=https://jobs.techstars.com/jobs?q=machine+learning"` |

Company types: ai_lab, ai_startup, big_tech, enterprise, consulting, academia, government, other.
Industries: finance, healthcare, high_tech, public_sector, education, other.

Example from "I'm a data scientist in Columbus, open to remote, want $150K+, love healthcare, no consulting":

```bash
jobpilot setup --role "Data Scientist" --role "Machine Learning Engineer" --area "Columbus, OH" --remote \
  --min-base 150000 --industry healthcare --avoid-type consulting
```

`setup` prints the resulting search in plain words. Read it back and fix anything they correct (run `setup`
again with just that option). It only changes what you pass, and refuses invalid values without writing.

Anything else: `jobpilot config set <dotted.key> <yaml value>` (e.g. `matching.shortlist_min 75`), validated
the same way. Never edit `config.yaml` by rewriting it from memory; use these commands or a targeted edit.

## 4. Agreement to model calls

Scoring, tailoring and prep send the profile and job postings to the model backend. JobPilot refuses all
model calls until the user agrees. Tell them in two or three sentences what goes where (`jobpilot doctor`
prints the destination) and ask. Only after a clear yes:

```bash
jobpilot setup --allow-model-calls
```

Don't fold this into the preferences `setup` call unless they've already said yes to it.

## 5. First run

```bash
jobpilot doctor          # backend, browser, profile
jobpilot discover        # company boards (fast, no browser)
jobpilot match           # score and shortlist
```

Then show them the top of the shortlist and offer to tailor one. Once they've seen results they like,
offer job sites (`discover --browser`) and a daily schedule, and run them only if they say yes.
