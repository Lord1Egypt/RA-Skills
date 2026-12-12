# JobPilot commands

Every command takes `--help`. Job keys look like `greenhouse:acme/12345`; `jobpilot list` shows them.

| Command | What it does |
|---|---|
| `jobpilot init` | Create your workspace: config.yaml and data/. Your files live here, apart from JobPilot's code. |
| `jobpilot where` | Show which workspace (config.yaml and data/) JobPilot is using. |
| `jobpilot setup` | Set your search from plain answers: roles, where you can work, pay, company preferences. Built for AI assistants to call from a conversation; only the options you pass change. Prints the result. |
| `jobpilot profile-schema` | The fields of data/profile.yaml, for an AI assistant writing it from your resume. |
| `jobpilot profile-validate` | Check data/profile.yaml loads, and say what's still missing. |
| `jobpilot profile-import` | Parse one or more resume variants into data/profile.yaml (review and edit it afterwards). |
| `jobpilot discover` | Pull new postings from all sources. |
| `jobpilot add-url` | Import one posting you found anywhere (ATS links are fetched via API, others via your browser). |
| `jobpilot import-page` | Import jobs from results pages you saved in your normal browser (for sites that block automation). |
| `jobpilot check-open` | Check whether shortlisted and in-progress postings are still open; mark closed ones. |
| `jobpilot browser-login` | Sign in to LinkedIn / Indeed / others once in JobPilot's own browser profile. |
| `jobpilot debug-board` | Show exactly what the reader sees on a board page, and save it to data/debug/. |
| `jobpilot match` | Prefilter and Claude-score discovered jobs; shortlist the strong ones. Safe to rerun: it continues with whatever is still unscored. |
| `jobpilot list` | List jobs (default: shortlist and in-flight). |
| `jobpilot show` | Posting, match analysis and history for one job. |
| `jobpilot locations` | Preview the location rules on your tracked jobs (changes nothing). `match` applies them. |
| `jobpilot tailor` | Generate a tailored, fact-checked resume + cover letter. |
| `jobpilot prepare` | Read the employer's form and plan every field (adds to the packet you'll approve). |
| `jobpilot answer` | Answer a form field marked as needing your input (match by label text). |
| `jobpilot review` | Review queued packets and approve, reject or edit them. This is the only way to approve. |
| `jobpilot edit` | Edit the resume / cover letter in $EDITOR; creates a new packet version and re-runs the fact check. |
| `jobpilot submit` | Fill and submit an APPROVED application (refuses anything else). |
| `jobpilot status` | Record what happened next: interviewing, offer, declined, withdrawn, not_pursuing, archived. |
| `jobpilot followed` | Company boards JobPilot follows beyond your companies list (because a relevant job turned up there). |
| `jobpilot find-board` | Find a company's public Greenhouse / Lever / Ashby board, for the companies list in config.yaml. |
| `jobpilot drop` | Stop pursuing a job before applying (gaps, red flags...). It leaves the shortlist for good, any approval is revoked, and reposts of the same role are screened out automatically. Undo with `restore`. |
| `jobpilot restore` | Put a job you dropped back on the shortlist. |
| `jobpilot stats` | Pipeline counts. |
| `jobpilot export` | Export the tracker to CSV. |
| `jobpilot agent` | Let Claude drive discover -> match -> tailor -> prepare -> queue (needs llm.backend: api). |
| `jobpilot run` | Fixed pipeline on either backend: discover -> match -> tailor top N -> prepare -> queue. |
| `jobpilot doctor` | Check that the configured LLM backend is set up. |
| `jobpilot dashboard` | Local web dashboard for the pipeline and approvals (binds to 127.0.0.1 only). |
| `jobpilot ats-score` | ATS match score (0-100) for a job: the tailored resume, or any resume file you give. |
| `jobpilot stories` | Build your STAR/CAR interview story library (data/stories.yaml) from your profile. |
| `jobpilot prep-kit` | Interview prep kit for technical-learning-lab: its mock-interview skill then practises with your real stories and gaps for this job. |
| `jobpilot prep` | Interview prep for a tailored job: same names/numbers as its resume, likely verification questions. |
| `jobpilot consistency` | Compare your profile with your LinkedIn export, GitHub repos and portfolio (data/public/). |
| `jobpilot config` | Read or change config.yaml (comments are kept; changes are validated first). Subcommands: get, set, show. |
| `jobpilot schedule` | Run match automatically on your Mac (launchd). Subcommands: install, remove, run-now, status. |
