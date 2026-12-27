# Privacy

This bundle's privacy claim is structural, not a promise:
data never leaves the machine because there is no server, no
account, no upload, and no telemetry. Nothing in this repo
phones home. The scripts use the standard library only and
make no network calls.

## The local-only rule

- The master profile lives in the user's local workspace
  only, outside any public repository.
- The skill repo ships templates and scripts only, zero
  personal data. The worked examples use fictional sample
  data, labeled as such on every file.
- The working folder (`job-hunt/`) holds postings, resumes,
  letters, and notes. It is covered by the repo
  `.gitignore` patterns, and it must never be committed to
  a public repository.
- No script in this bundle reads an inbox, a browser, or a
  job board. Tracking updates come from the user.

## The fork flaw, and why it matters here

A widely forked public job-search workflow (created March
2026, tens of thousands of stars and forks by October 2026)
told users to fork its public repository and fill in a
profile. A fork of a public repository is always public.
Its setup wrote the candidate's name, contact details,
employment history, and salary expectations into tracked
files, so personalized profiles were published to GitHub.
A later audit sampled 120 public forks and found a small
percentage carrying replaced personal details, projecting
hundreds of exposed profiles across all forks. The
documented fix is a private repository, or a local clone
that is never pushed.

Lesson for this bundle, stated as a rule: never instruct
the user to fork or push a repository containing their
profile. The master profile lives locally. The skill repo
never contains it. This is why the privacy guard exists,
and why it is loud.

## The privacy guard

`scripts/privacy_guard.py` checks a profile path before
the first tailoring run:

1. If the path sits inside a git work tree with a remote
   configured, it reports a loud warning and exits 1,
   unless the user passes `--confirm-private` after
   verifying the remote repository is private. The guard
   cannot verify privateness from the local machine, so it
   asks the user to verify, and records the confirmation.
2. If the repository's `.gitignore` does not cover the
   profile filename, it reports a finding: add the pattern
   before writing personal details.
3. If the profile contains salary expectations with
   numbers, it warns that salary details are in the file,
   and repeats the local-only rule.

The guard is a safety net, not proof. A private repository
can be made public later by one settings change. Local
only, outside any repository, is the safest home for the
profile, and the guard says so in its output.

## .gitignore guidance

The repo ships a `.gitignore` covering profile files,
working folders, postings, resumes, letters, answers, and
tracker files. When the user keeps the working folder
outside the skill repo (recommended), add the same patterns
to that folder's repository, or keep the folder outside any
repository at all. When in doubt, keep it outside.

## Salary and sensitive details

Salary expectations, authorization status, and contact
details are sensitive. Rules:

- Salary expectations stay out of the master profile unless
  the user insists. If present, they stay local only, and
  they never appear in a resume, a letter, or a tracker
  note that could be shared.
- Work authorization status is stated in the profile only
  as the user words it, and only because the fit gate needs
  it for knockout checks. It never appears in outputs.
- The bundle never asks for government ID numbers, account
  numbers, or passwords. If a posting asks for them in an
  application form, that is the user's decision on the
  employer's own site, never the bundle's business.

## No telemetry, no accounts, no uploads

Stated plainly for the listing page: this bundle has no
accounts, no sign-in, no analytics, no telemetry, no
upload, and no paid tier. It cannot leak what it never
collects or sends. The only files it writes are the ones
the user asks for, in the user's own workspace.
