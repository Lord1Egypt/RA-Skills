# Honest Job Hunt

One master profile becomes a tailored resume, cover letter,
interview brief, and tracker entry per job posting, with a fit
gate first and an evidence check that blocks any claim you
cannot back up.

## What it is

A free skill bundle that runs inside your own agent. Seven
stage skills, one `SKILL.md` each, in `skills/`:

1. `master-profile`: build the kitchen-sink master profile.
2. `fit-gate`: deterministic gate verdict before tailoring.
3. `resume-tailor`: tailored resume, keyword coverage estimate,
   honesty report.
4. `honesty-check`: offline evidence trace, format checks, PDF
   round-trip check.
5. `cover-letter`: grounded cover letter, under 250 words.
6. `interview-prep`: written interview brief from the profile
   only.
7. `tracker`: local tracker, one folder per application,
   follow-up dates and stats.

Four offline scripts in `scripts/` do the deterministic work:
evidence trace, keyword coverage, fit gate, and privacy guard.
Stdlib Python only. No install, no key, no network call.

## The honesty rule

Only facts from the master profile plus answers given in the
session may appear in any output. Gaps are flagged, never
filled in. A coverage figure is always a labeled estimate of
wording overlap, never a score about how a real hiring system
will rank the resume. This bundle never submits applications
and never fills in forms. It drafts. You send.

> **READ EVERY DOCUMENT YOURSELF BEFORE YOU SEND IT.** The
> bundle drafts from your own records. It does not know an
> employer, and it must never invent company facts, numbers,
> or credentials.

## Privacy, by structure

The master profile lives in your local workspace only, outside
any public repository. The skill repo ships templates and
scripts only, zero personal data. The privacy guard script
refuses to run quietly when the profile sits inside a git
repository with a remote, because a public fork publishes
whatever is committed to it. See `references/privacy.md`.

## Quick start

```text
cp templates/master-profile.md ~/job-hunt/master-profile.md
# Fill it in with only what is true, then:
python3 scripts/privacy_guard.py check --profile ~/job-hunt/master-profile.md
python3 scripts/fit_gate.py gate --master ~/job-hunt/master-profile.md --jd posting.txt
```

Then follow the chain in `SKILL.md`. Worked examples with
clearly labeled fictional sample data are in `examples/`.

## Files

- `SKILL.md`: the bundle entry, the rules that bind all stages.
- `skills/*/SKILL.md`: one stage skill each.
- `references/`: honesty rules, offline ATS checks, privacy.
- `templates/`: master profile, resume, cover letter,
  interview brief, tracker, audit report, follow-up email.
- `scripts/`: the four offline checkers.
- `examples/`: a full chain and a gap verdict, sample data.
- `tests/`: the planted-fault suite. Run it with
  `python3 -m unittest discover -s tests`.

## Measured

See `MEASUREMENTS.md` for the figures this build actually
measured. No figure in this repo is estimated. Coverage
figures produced by the scripts are labeled estimates of
wording overlap, by design, and are never presented as
employer outcomes.

## License

MIT. See `LICENSE`.
