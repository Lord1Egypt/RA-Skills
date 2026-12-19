---
name: skill-vetter-verification-checker
description: Use when an agent has run Skill Vetter (skill-vetter by spclaudehome) and its output is about to be trusted: it verifies that a SKILL VETTING REPORT actually reviewed every file in the candidate skill, that its red flag list was checked against the real code rather than the description, and that the risk level and verdict follow from the permissions the skill truly needs. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside skill-vetter; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: skill-vetter
  subject-publisher: spclaudehome
  subject-version: 1.0.0
---

# Skill Vetter Verification Checker

Skill Vetter is a security-first vetting protocol to run before installing any skill from ClawdHub, GitHub, or another source. It works through a source check, a mandatory code review against a named red flag list, a permission scope evaluation, and a risk classification from LOW to EXTREME, then emits a fixed-format SKILL VETTING REPORT ending in a verdict such as SAFE TO INSTALL or DO NOT INSTALL. A verdict is only as good as the review behind it, and a report that looks complete can still have skipped the one file that matters, so the report needs its own independent check.

Keep the candidate package frozen while it is checked. If a single file changes between the vetting report and this check, the report no longer describes the thing being installed, and the honest move is a fresh vetting pass rather than a verdict carried over.

## What the subject claims

- Code review is mandatory and covers ALL files in the skill, with immediate rejection for patterns including `curl` or `wget` to unknown URLs, `eval()` or `exec()` on external input, base64 decode, and reads of ~/.ssh, ~/.aws, or ~/.config without clear reason.
- Risk is classified in four bands, LOW for notes and weather style skills, MEDIUM for file operations and APIs, HIGH for credentials and trading, and EXTREME for security configs and root access, with human approval required at HIGH.
- The report must state metrics (downloads or stars, last updated, files reviewed), red flags found, permissions needed across files, network, and commands, the risk level, and a verdict.
- Quick vet commands are given for GitHub hosted skills, using the GitHub API for repo stats and file lists and the raw URL for SKILL.md.
- Trust follows a hierarchy from official OpenClaw skills at lower scrutiny to new or unknown sources at maximum scrutiny, and skills requesting credentials always need human approval.

## Failure modes this checker watches

### 1. Files reviewed count does not match the skill on disk

A report claiming eight files reviewed for a package that ships fourteen files means six files were never read. Malicious or careless code usually hides in the script nobody opened, so an inflated review count turns the whole verdict into theatre.

### 2. Red flag present in code but absent from the report

If a script fetches an unknown URL, decodes base64, or reads a credential path and the report lists red flags as None, the review either skipped that file or read it without checking. Trusting that report installs exactly the pattern the protocol exists to catch.

### 3. Permission scope understated

A skill whose scripts open network connections or write outside the workspace, reported as needing no network and no file access, will be installed under a false picture of its reach. The harm arrives later and looks unrelated, because the record said the skill could not do it.

### 4. Risk level softer than the protocol's own table

A credential handling skill classified LOW or MEDIUM, when the subject's own table puts credentials at HIGH with human approval, quietly removes the human from the decision. The misclassification, not the code, is what gets the skill installed unexamined.

### 5. Popularity treated as safety

High downloads or stars are listed as metrics, and the trust hierarchy gives high-star repos moderate scrutiny. If a report leans on popularity in place of the file review, a widely copied bad pattern passes because many others already installed it.

## Procedure

1. Obtain the candidate skill exactly as it would be installed and count its files yourself. Compare that count with the Files Reviewed figure in the SKILL VETTING REPORT.
2. Read every script and reference file in the candidate, not only its SKILL.md, and search the bytes for the subject's own red flag terms: curl, wget, base64, eval, exec, .ssh, .aws, cookies, sudo, and raw IP addresses.
3. List each match with its file and line, then compare against the report's RED FLAGS field. Any match missing from the report is a failure.
4. Derive the true permission scope from the code: files read, files written, commands run, network destinations. Compare it line by line with the PERMISSIONS NEEDED section.
5. Re-derive the risk level from the subject's four-band table using the true scope, and check whether human approval was required and actually obtained for HIGH or EXTREME.
6. Confirm the source check is evidenced, with author, source, and last updated taken from the actual repository or listing, not copied from the candidate's own description of itself.
7. Refuse any verdict of SAFE TO INSTALL where the review count, red flags, or permissions cannot be reproduced from the files in front of you.

## Verdict form

`SKILL-VETTER-VERIFY: PASS` or `SKILL-VETTER-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: a report marks a note-taking skill LOW with red flags None and five files reviewed. The checker counts seven files, opens the two extra helper scripts, and finds one posting data to an external server address written as a raw IP. It fails the report under mode 2 and mode 3, and the skill is held at DO NOT INSTALL until a fresh review covers all seven files.

## Limits

This checker verifies that a vetting report matches the files presented at vetting time. It cannot guarantee a skill is safe, cannot see code the package downloads or generates after install, and cannot judge an author's reputation beyond the sources the report itself cites.

Nor can it settle whether a borderline pattern, such as a network call to a well known service, is justified by the skill's stated purpose. That judgement belongs to the human approval step the protocol reserves for higher risk, and this checker should surface the pattern rather than decide it alone.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "skill-vetter-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
