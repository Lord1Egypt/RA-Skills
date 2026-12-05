---
name: verified-crons-method
description: The two rules behind verified crons — declared fields over accidents, and why agreeing twice is not verifying.
---

# The method behind verified crons

These two rules are the reason this skill exists. They are separated from `SKILL.md` on purpose:
the agent loads `SKILL.md` on every use, and these are read once by a human and applied always.

## Rule 6 — Read the declared field, never the accident

Almost every "the system is wrong" report is one shape: something read a value that was never
declared, and treated it as authoritative. A file's modification time standing in for a status.
A slug derived from a filename standing in for an identifier the plan declares itself. A log line
standing in for the intent of the person who wrote it. A free-text suffix standing in for an
enumerated state.

The question to ask, every time, before a value becomes a decision:

> Did this come from a field someone declared, or from an accident of the filesystem?

If it came from an accident, it is a hint, not a measurement — and it does not go into a report,
a close, or an approval. Write the field. Then write a guard that reads the field.

Two consequences worth carrying:

- **A declared field can be read from the wrong place.** If a document has a header and a body,
  the state lives in the header; a body can contain examples that look exactly like fields.
  In one week of audits, three separate checks were wrong for this reason alone.
- **What is computed cannot drift.** If the deadline is declared once, the "overdue" is computed
  daily against the calendar and cannot go stale. A status typed by hand is a citation waiting
  to be misquoted.

## Rule 7 — Two hands that agree are not a verification

The most expensive false confidence in this work is social, not technical. Two people look at the
same number, agree, and the number is wrong — because they ran the same query. Three coincidences
on the same method are one measurement with three signatures.

A verification changes the method, or it is a repetition. Concretely:

- Read it from a fresh process, not from the counter the job already printed.
- Recompute it instead of citing it: `sha256sum <file>` and nothing else — no `strip`, no
  normalizing. A hash whose calculation rule is not written down is indistinguishable from an
  invented one until someone recomputes it, and a hash of a file that does not exist is
  indistinguishable from an invented one until the file exists.
- If a check cannot fail, it is decoration. Every check needs a fixture that must trip it.
- And when a number is published, publish its unit and its source next to it — a figure read as
  a measurement and a figure read as a hope look identical once the context is gone.

## Why these seven

They are not a framework. They are the residue of a single week in which the same error appeared
nine times in nine disguises — and every one of them was found by a person distrusting the data,
not by a script checking itself. The rules exist so that the tenth one is caught by a guard
instead of by luck.

## Checklist

- [ ] The job reads back the artifact it produced, from a fresh process.
- [ ] Every guard exits non-zero on "cannot tell".
- [ ] Every check has a fixture that must trip, plus one that must pass.
- [ ] A separate job alerts on absence of reports, not only on errors.
- [ ] Each run appends one ledger line with timestamp, outcome and input fingerprint.
- [ ] A failure line names the control that failed.

## What this is not

It is not an observability stack, a metrics pipeline, or a dashboard. It is the minimum discipline that makes unattended work trustworthy, written down as five rules you can apply in an afternoon to whatever you already run.
