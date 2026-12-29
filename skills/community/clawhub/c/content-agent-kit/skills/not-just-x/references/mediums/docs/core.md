# Docs and developer writing

Technical documentation: READMEs, quickstarts, how-to guides and tutorials, API references, ADRs, runbooks, postmortems, changelogs, release notes and migration
guides. For code comments, commits, pull requests and issue text, see `../code/core.md`. The reader has a task and little time. Every claim
must match the code, the version or the incident.

## Read first

- **The code, diff, configuration or incident.** Verify each command, path, flag, version, default and behaviour. If you cannot
  check a claim, say so or turn it into a question.
- **The audience.** A new user needs the smallest working path; an operator needs commands and symptoms; a maintainer needs the
  decision and trade-offs. Do not mix all three in one page before the install section.
- **The project's own style.** Existing headings, command formatting, voice and terms win over this file.

## Never change

- Commands, flags, versions, paths, URLs, environment variables, config keys, error codes, permissions, numbers and defaults.
- Code examples that are tested, and output shown from a real command. If you edit an example, it must still run.
- API names, types, status codes, schema keys, migration steps, legal notices, security warnings and AI-use notes.
- A warning, limitation or prerequisite. Moving it lower is still hiding it.

## By document

| Document | Put first | Keep | Cut |
|---|---|---|---|
| README | What it is, who for, install, smallest example that runs | Requirements, limits, licence | Feature wall, bold label bullets, file tree nobody needs, "production-ready" |
| Quickstart | The one path that works | Exact commands, expected output | Background history before the first command |
| How-to guide / tutorial | The task, who it is for, what to prepare first | Numbered steps, expected result, troubleshooting | Feature tour, "simply", "just", "easy", "comprehensive guide" |
| API reference | What the call does, arguments, return, errors | Types, defaults, side effects, one example | Narration of internals, adjectives such as "powerful" |
| ADR | Title, status, context, decision, consequences | Alternatives considered, trade-offs | "Best practice" without a reason |
| Runbook | Trigger and symptoms, then exact diagnosis and fix commands | Verification, rollback, escalation | "Investigate the issue", missing thresholds |
| Postmortem | Impact (users, duration, data), timeline, cause, resolution | What helped, what hurt, actions with owner and date | Blame, drama, vague "human error" |
| Changelog / release notes | User-visible changes, breaking changes first | Migration steps, dates, versions | "Various improvements", internal file tours |
| Migration guide | Who is affected, what changed, deadline | Before/after example, command, rollback | "Seamless", hidden breaking change |

## How it reads

- Headings name the task or the finding: "Send your first message", "Why the worker restarts at midnight". Not "Overview" or
  "Introduction".
- Lead each section with the point or command; keep prerequisites and warnings before the step they affect.
- Use numbered steps when order matters, bullets when the reader looks things up, prose when the reason matters.
- Cut "powerful", "seamless", "robust", "effortless", "blazing fast" and "production-ready" unless a number or test follows.
- A vague release claim ("meningkatkan keandalan sistem secara signifikan") should not vanish silently: keep a plainer version and ask for the number, or turn it into `[fill in: ...]`.
- Keep the reader's language: Indonesian docs use imperative verbs (*Pasang*, *Jalankan*, *Periksa*), standard technical terms and
  one consistent *Anda* or *kamu*.

## Examples

**README intro, English**

> Before: Tidemark is a powerful, seamless and robust CLI that empowers developers to effortlessly manage database migrations.
>
> After: Tidemark runs database migrations from the command line. Each migration runs in a transaction, except on MySQL.

**Runbook, Indonesian**

> Before: Apabila terjadi kendala pada layanan, segera lakukan investigasi menyeluruh dan pastikan sistem kembali normal.
>
> After: Kalau antrean pesanan naik di atas 500, periksa `redis-cli LLEN queue:orders`. Kalau lebih dari 1.000, jalankan `npm run workers:scale -- 4` dan cek grafik 5 menit kemudian.

## Second pass for this medium

- Can a reader copy every command and example and get the stated result?
- Are versions, paths, flags, error codes, defaults and limits unchanged?
- Is the first screen of the page enough to install or solve the task?
- Is any limitation, warning or prerequisite buried below the fold?
