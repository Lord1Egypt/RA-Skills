---
name: honest-job-hunt-fit-gate
description: |
  Run the deterministic fit gate before any tailoring: must-have
  coverage plus a hard-knockout list, with a labeled verdict and
  an explicit override record. Use when a posting and a master
  profile both exist and no resume work has started yet.
license: MIT
metadata:
  version: "0.1.0"
---

# Fit Gate

The gate runs before any tailoring, and it cannot be skipped
quietly. Its job is to stop wasted work: a posting with a hard
knockout should get a HOLD verdict and an honest conversation,
not an hour of resume writing followed by a rejection. The
gate is deterministic. It counts and checks. It does not
judge quality, and its thresholds are internal draft-quality
thresholds, labeled as such, never employer outcomes.

## Inputs

- `master-profile.md`, built per `skills/master-profile/SKILL.md`.
- The posting text, as a file, supplied by the user. A job
  title alone is not input. If the posting text is missing,
  stop and ask for it.
- Optional: an answers file with `[A1]` session answers, for
  questions the gate raises.

## Steps

### 1. Split the posting

Read the posting and split its requirements into two lists:

- Must-have: lines under headings such as Requirements,
  Must have, Qualifications, or Required. Also any line that
  says "required" outright.
- Preferred: lines under Nice to have, Preferred, Bonus, or
  "a plus".

Record the exact wording of each requirement. Do not
paraphrase a requirement into a weaker form. If a posting
has no visible split, treat every listed requirement as
must-have and say so in the report.

### 2. Count must-have coverage

Run the coverage script against the master profile, not
against a resume (no resume exists yet):

```text
python3 scripts/keyword_coverage.py check --master <profile> --jd posting.txt
```

The script reports required coverage and preferred coverage
separately, with the exact missing terms. Keep the label
attached to every figure. The gate uses the required
coverage count only, as one input among others.

### 3. Check the hard knockouts

A knockout is a single missing item that ends the candidacy
on the posting's own terms. Check each, against the master
profile plus session answers:

1. Required credential: the posting requires a named
   certification, license, or clearance, and the profile
   holds no matching credential with a year.
2. Required degree: the posting requires a named degree, and
   the profile holds no matching degree.
3. Location: the posting requires onsite or hybrid work in a
   named place, and the profile states a location that
   cannot meet it, or states nothing and the user has not
   answered.
4. Work authorization: the posting requires authorization
   for a named country, and the profile does not confirm it.

A knockout is reported with the exact posting line and the
exact profile silence. "Probably fine" is not a finding. If
the profile is silent and the user has not answered, the
knockout is UNCONFIRMED, and the gate verdict is HOLD until
the user answers.

### 4. Verdict

Three verdicts, no others:

- PROCEED: no knockouts, and required coverage at or above
  the internal threshold of 70 percent of must-have terms
  found in the profile. Labeled: internal draft-quality
  threshold, not an employer outcome.
- STRETCH: no knockouts, required coverage below 70
  percent. Tailoring may proceed, but the honesty report
  must name the gaps, and the cover letter must address
  them. A STRETCH verdict is a warning, not a promise.
- HOLD: one or more knockouts, confirmed or unconfirmed.
  No tailoring until each knockout is answered. If a
  knockout is confirmed missing, the honest outcome is
  usually a No verdict with a better-fit title to search
  for instead. See `examples/02-gap-verdict/`.

### 5. Override, recorded

The user may override any verdict explicitly, in their own
words. An override is recorded in the application log with
the verdict overridden, the reason given, and the date.
Record it with the script:

```text
python3 scripts/fit_gate.py gate --master <profile> --jd posting.txt --override "reason in the user's words" --append-log applications/company-role-date/notes.md
```

An override never edits the gate result. Both stay visible:
the gate said HOLD, the user overrode it, for this reason.

## Output

The gate report, in this fixed shape:

```text
FIT GATE: PROCEED | STRETCH | HOLD
Knockouts: none | <one line each, with posting quote>
Required coverage: <n> of <m> must-have terms found in the profile (labeled estimate)
Missing must-have terms: <exact terms>
Preferred coverage: <n> of <m> preferred terms found (labeled estimate)
Override: none | <reason and date>
Next: <tailor | answer the knockout questions | search the better-fit title>
```

Show the report, then stop. Tailoring starts only when the
user confirms PROCEED or STRETCH, or records an override.
