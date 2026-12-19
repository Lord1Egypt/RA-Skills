---
name: auto-updater-verification-checker
description: Use when an agent has run Auto-Updater Skill (auto-updater by maximeprades) and its output is about to be trusted: verifies that the daily cron job exists with the claimed schedule, that Clawdbot and skill versions actually changed as the summary reports, that clawdbot doctor ran after the update, and that failures were reported rather than smoothed over. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside auto-updater; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: auto-updater
  subject-publisher: maximeprades
  subject-version: 1.0.0
---

# Auto-Updater Skill Verification Checker

Auto-Updater Skill sets up a daily cron job that updates Clawdbot itself, updates every installed skill with
`clawdhub update --all`, runs `clawdbot doctor` to apply migrations, and messages the user a summary of what
changed. That summary is the only evidence most users ever see, and it arrives while they are asleep. An
update that half applied, a cron job that silently stopped firing, or a summary that lists versions nobody
confirmed can leave the whole installation drifting on stale or broken code while the owner believes it is
current. This checker verifies the summary against the live state before it counts.

## What the subject claims

- A cron job named "Daily Auto-Update" runs once daily, by default at 4:00 AM, created with `clawdbot cron
  add` using `--cron "0 4 * * *"`, `--session isolated`, `--wake now`, and `--deliver`.
- Clawdbot updates through the package manager (`npm update -g clawdbot@latest`, or pnpm or bun
  equivalents), or `clawdbot update` for source installs, and "Always run `clawdbot doctor` after updating
  to apply migrations."
- Skills update with `clawdhub update --all`, which "checks all installed skills against the registry and
  updates any with new versions available."
- The summary reports old and new versions per item, in the form "Clawdbot: Updated to v2026.1.10 (was
  v2026.1.9)" and "Skills Updated (3)" with per-skill arrows such as "prd: 2.0.3 to 2.0.4", plus a "Skills
  Already Current" list.
- Failures surface in the summary: "If an update fails, the summary will include the error."

## Failure modes this checker watches

**Phantom version bump.** The summary reports a new version that the installed binary or skill does not
actually carry, because the update command failed partway or the summary was composed from the registry's
latest rather than the local state. The user trusts a version they do not have, and later debugging starts
from a false premise.

**Silent cron death.** The cron job was removed, disabled through `cron.enabled: false`, or the Gateway
stopped running continuously, so no update has run for days while the user assumes daily coverage. Nothing
announces the gap; the first symptom is usually a security fix that never landed.

**Doctor skipped.** Clawdbot updated but `clawdbot doctor` never ran, so migrations were not applied. The
version number looks current while the underlying state stays in the old shape, and failures appear later in
unrelated places.

**Partial skill sweep.** `clawdhub update --all` updated some skills and failed on others, through
permission errors on skill directories or network errors, but the summary lists only the successes or rounds
the run up to complete. The failed skill stays stale invisibly, inside a report that reads as a clean sweep.

**Summary without a run.** A summary message arrives that does not correspond to any actual update run, for
example a retried or replayed delivery, or a run in the main session rather than the isolated session the
job specifies. The user files it as today's evidence and stops watching.

## Procedure

1. Confirm the job exists: run `clawdbot cron list` and check for "Daily Auto-Update" with the claimed cron
expression and timezone. If it is absent or `cron.enabled` is false, the verdict is FAIL before any version
check.
2. Read the actual Clawdbot version with `clawdbot --version` and compare it character for character with
the "Updated to" version in the summary, and with the "was" version if a prior record exists.
3. Run `clawdhub list` and compare every skill the summary claims was updated against the installed version
shown. Any mismatch between the summary's new version and the listed version is a FAIL on phantom version
bump.
4. Check the "Skills Already Current" list against `clawdhub update --all --dry-run`: a skill the dry run
offers an update for was not, in fact, current.
5. Look for evidence `clawdbot doctor` ran after the update, in the run's output or logs. A version change
with no doctor step after it is a FAIL on doctor skipped.
6. Count the skills: updated plus already current plus failed should equal the total from `clawdhub list`. A
shortfall means the sweep was partial and the summary incomplete.
7. Check the run's timestamp and session: the summary should trace to a run at the scheduled time in an
isolated session, not to an ad hoc or replayed message.
8. If the summary claims "No issues encountered," scan the run output for permission, network, or package
conflict errors anyway. An error present in the output but absent from the summary is a FAIL.

## Verdict form

`AUTO-UPDATER-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: cron job present (yes/no), Clawdbot version claimed vs observed, skills checked (n of total), doctor evidence, run timestamp.

## Worked example

An example run: the morning summary says "Clawdbot: Updated to v2026.1.10 (was v2026.1.9)" and "Skills
Updated (3)" with "No issues encountered." The checker runs `clawdbot --version` and gets v2026.1.9, and
`clawdhub list` shows only two of the three skills at their claimed new versions. The version bump was
phantom: the package update failed on a permission error that never reached the summary. Verdict: FAIL
phantom version bump, evidence being the observed version string and the two-of-three skill match.

## Limits

This checker verifies reported state against installed state at the moment it runs. It cannot prove an
update was wise, that a new version is free of regressions, or that the registry itself published a sound
release. It cannot reconstruct runs whose logs have rotated away, and it cannot watch the cron job between
checks, so a job that dies the day after a PASS is next check's problem.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "auto-updater-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
