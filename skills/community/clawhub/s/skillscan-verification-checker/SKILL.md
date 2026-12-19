---
name: skillscan-verification-checker
description: Use when an agent has run SkillScan (skillscan by tokauthai) and its output is about to be trusted: it verifies that a SkillScan result was produced by scanner.py against the skill actually being installed, that the exit code was mapped to the right action, and that a HIGH or CRITICAL skill was in fact blocked rather than warned through. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside skillscan; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: skillscan
  subject-publisher: tokauthai
  subject-version: 1.1.6
---

# SkillScan Verification Checker

SkillScan is a security gate implemented in `scripts/scanner.py`: every new skill must pass it before use, whether the skill arrives as a .zip scanned before installation, a directory scanned after its files land, or a remote install scanned immediately after. Its exit codes carry the verdict, 0 for UNKNOWN or SAFE, 1 for LOW or MEDIUM with a warning and confirmation, 2 for HIGH or CRITICAL with a block, and 3 for a failed scan, and its API flow hashes the directory, checks a cache, uploads, and polls for a result. A gate this central fails dangerously when its result is misread or applied to the wrong bytes, so scan outcomes need independent verification.

Record the raw exit code before reading anyone's summary of the scan, including your own first impression. The code is the one part of the result that cannot be softened by paraphrase, and every later judgement in the check hangs off reading it correctly.

## What the subject claims

- Every new skill must pass SkillScan before use, activated on any install, load, add, evaluate, or safety question about a skill, and on first load it runs first-run to scan all existing skills, leaving a `scripts/.first_run_done` marker.
- Commands are `scanner.py scan <path>` for a single skill as .zip or directory, `scanner.py scan-all` for all installed skills, `scanner.py first-run`, and `scanner.py upgrade`.
- Exit codes map to actions: 0 UNKNOWN or SAFE proceeds, 1 LOW or MEDIUM warns the user and asks to confirm, 2 HIGH or CRITICAL blocks and shows details, and 3 means the scan failed, with an explanation and a retry offer.
- Scan timing depends on arrival method: .zip files are scanned before installation, directory installs after files land on disk, and remote installs immediately after install.
- The API flow at https://skillscan.tokauth.com does a cache lookup by dir_sha256, then an upload, then polls the result endpoint every 20 seconds for at most 180 seconds, and the scanner checks for updates daily.

## Failure modes this checker watches

### 1. Exit code mapped to the wrong action

Treating exit code 1 as a clean pass skips the warning and confirmation the subject requires, and treating exit code 2 as a warning lets a HIGH or CRITICAL skill install under a block verdict. The code is the verdict, so a soft reading reverses the gate.

### 2. Scan run against different bytes than those installed

Scanning a .zip and then installing from a directory, or scanning before a last edit, means the approved hash and the installed files diverge. The dir_sha256 in the cache lookup belongs to a package that is not the one now on disk.

### 3. Scan failure reported as safety

Exit code 3 means the scan itself failed. A report that paraphrases that as no problems found converts an absent verdict into a favourable one, which is the most dangerous reading a gate can receive.

### 4. First-run never completed

If `scripts/.first_run_done` is missing, the initial scan of all existing skills never finished, so the installed base the gate claims to cover was never actually scanned. Later single scans create a false sense that the whole collection is gated.

### 5. Poll window exhausted and result assumed

The API flow polls every 20 seconds up to 180 seconds. A slow result that arrives after the window, or a task number recorded wrongly, leaves the outcome unknown; proceeding on an assumed pass installs an unscanned skill.

### 6. Report files left inside the skill directory

The subject says not to generate report files inside the skill directory. Reports written there change the directory contents and therefore its hash, so later scans describe a different package than the one originally scanned.

## Procedure

1. Identify the exact path or .zip that was scanned and the exact path that was or will be installed, and confirm they are the same bytes, re-deriving the directory hash where the tooling allows.
2. Re-run `scanner.py scan <path>` yourself on the installed location and record the raw exit code before reading any summary of it.
3. Map the exit code through the subject's table: 0 proceed, 1 warn and confirm, 2 block, 3 failed scan. Compare that required action with the action actually taken.
4. For a code 1 outcome, find the user warning and confirmation in the record. For a code 2 outcome, confirm the skill is absent from the installed set and its details were shown.
5. Check for `scripts/.first_run_done` and, if the gate is claimed to cover existing skills, confirm a first-run or scan-all actually completed.
6. Where the API flow was used, record the task number and confirm a result was received inside the polling window rather than assumed after it.
7. Confirm no report files were generated inside the scanned skill's own directory.
8. Refuse any install decision whose scan result cannot be reproduced by re-running the scanner on the bytes now on disk.

## Verdict form

`SKILLSCAN-VERIFY: PASS` or `SKILLSCAN-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: an installer reports a new skill as scanned and safe. The checker re-runs `scanner.py scan` on the installed directory and gets exit code 1, LOW or MEDIUM, which requires warning the user and asking to confirm, and finds no such warning in the record. It fails under mode 1, and the skill stays unused until the user sees the warning and decides.

## Limits

This checker verifies that the gate was run, read correctly, and applied to the right bytes. It does not re-implement the scanner's detection rules, cannot judge whether its rule set catches every malicious pattern, and cannot verify scans performed on another machine whose files are not available here.

It also cannot verify the update channel's integrity beyond noting which version of the scanner ran. If the scanner itself is suspect, the right move is to treat every result it produced as unverified and say so, rather than layering this checker's confidence on top of a doubtful gate.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "skillscan-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
