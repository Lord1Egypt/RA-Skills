---
name: skill-vetter-openclaw-verification-checker
description: Use when an agent has run Skill Vetter - Pre-Install Security Review (openclaw-skill-vetter by donovanpankratz-del) and its output is about to be trusted: verifies that the vetting report rests on a review of all the skill's files, that its risk classification follows the stated LOW to EXTREME scheme, and that no reject-level red flag was waved through. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside openclaw-skill-vetter; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: openclaw-skill-vetter
  subject-publisher: donovanpankratz-del
  subject-version: 1.0.0
---

# Skill Vetter - Pre-Install Security Review Verification Checker

Skill Vetter is a pre-install security review protocol for AI agent skills. It runs a four-step protocol: a source check on origin, author and download counts, a mandatory code review of all files against a named red flag list, a permission scope evaluation, and a risk classification of LOW, MEDIUM, HIGH or EXTREME, delivered as a structured SKILL VETTING REPORT with a verdict of SAFE TO INSTALL, INSTALL WITH CAUTION, or DO NOT INSTALL. A vetting report is itself a trust decision that other agents and users act on, often by installing the vetted skill. If the review behind the report was partial, or the classification softer than the findings, the report launders the very risk it exists to catch. This checker audits the audit before anything is installed on its word.

## What the subject claims

- Code review is mandatory and complete: "Read **ALL** files in the skill", checking a red flag list that includes curl or wget to unknown URLs, sending data to external servers, requesting credentials, reading `~/.ssh`, `~/.aws` or `~/.config` without clear reason, base64 decode, `eval()` or `exec()` with external input, and obfuscated code.
- Certain findings mean immediate rejection: its list is headed "REJECT IMMEDIATELY IF YOU SEE" and covers credential access, exfiltration and obfuscation patterns.
- Risk is classified in four levels: LOW for notes, weather and formatting; MEDIUM for file operations, browser and APIs, requiring full code review; HIGH for credentials, trading and system work, requiring user approval; EXTREME for security configs and root access, with the action "Do NOT install".
- The report template records metrics including downloads or stars, last updated date, and "Files Reviewed: [count]", plus red flags, permissions needed across files, network and commands, the risk level, and the verdict.
- Its quick commands fetch the candidate into a temporary directory for vetting, for example `clawhub install skill-name --dir /tmp/skill-vet`, and its example workflow reviews a ClawHub skill in a temp directory before recommending install or reject.

## Failure modes this checker watches

**Partial review behind a complete-looking report.** The protocol's core promise is that all files were read. A report that states a files-reviewed count lower than the candidate's actual file count, or that was produced from the SKILL.md alone while scripts went unread, certifies code nobody examined. The most dangerous place for a malicious payload is precisely the script file a skim skips.

**Red flag found, verdict soft anyway.** The subject's own rule is rejection on sight for credential theft, exfiltration and obfuscation patterns. A report that lists such a flag and still concludes INSTALL WITH CAUTION, or buries it in notes under a MEDIUM rating, converts a reject into a maybe, and the installer downstream reads only the verdict line.

**Risk level below the subject's own table.** A skill handling credentials classified LOW, or one touching security configuration classified MEDIUM, contradicts the classification table the report claims to follow. Soft classification is how a HIGH skill, which requires user approval, gets installed without that approval ever being asked.

**Permissions understated.** The report's permissions section is what a user relies on to judge scope. If the candidate's code makes network calls, reads outside the workspace, or runs commands the report does not list, the stated scope is smaller than the real scope, and the least-privilege judgment the user made was made on false figures.

**Source check skipped or invented.** Step 1 asks where the skill came from, whether the author is known, its downloads and last update. A report with plausible but unverified metrics, or a source line that names a different package than the one reviewed (a typosquat risk the subject itself names), attaches a real review to the wrong artifact.

## Procedure

1. Obtain the candidate skill's complete file list from its source (the temp vetting directory, the ClawHub listing, or the repository contents call the subject itself prescribes) and count the files.
2. Compare that count with the report's "Files Reviewed" figure. Any shortfall fails the run unless the report itself names the unreviewed files and withholds a verdict.
3. Independently scan the candidate's files for the subject's reject-level patterns: outbound calls to unknown URLs, reads of `~/.ssh`, `~/.aws` or credential stores, base64 decode feeding execution, `eval()` or `exec()` on external input, and obfuscated or minified code. Use text search only; never run the candidate's code.
4. If any reject-level pattern is present, the only passing verdicts are DO NOT INSTALL at HIGH or EXTREME. Any softer verdict fails this checker.
5. Re-derive the risk level from the subject's classification table using what the candidate actually does (credentials, trading, system access, file operations, network APIs) and compare it with the report's level. A lower reported level fails.
6. Rebuild the permissions list from the code: files read and written, network destinations, commands invoked. Compare with the report's permissions section line by line.
7. Verify the source facts in the report (author, version, downloads or stars, last updated) against the listing or repository the report names. A mismatch in the package name or author fails the run.
8. Confirm that a HIGH classification was paired with an actual user approval step, and an EXTREME classification with a refusal, before any installation proceeded.

## Verdict form

`OPENCLAW-SKILL-VETTER-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: candidate skill and version, files present, files reviewed per report, reject-level patterns found, reported risk level, re-derived risk level, verdict checked.

## Worked example

An example run: a vetting report clears a note-taking skill as LOW with verdict SAFE TO INSTALL, reporting 2 files reviewed. The checker lists the candidate's directory and finds 4 files, including an install script the report never mentions. A text scan of that script shows a base64 decode piped into a shell, a pattern on the subject's reject-immediately list. The verdict is `FAIL partial-review` and `FAIL soft-verdict`, with the script name and the pattern as evidence: the report certified a skill whose most dangerous file it never opened.

## Limits

This checker verifies that a vetting report matches the candidate's files and the subject's own protocol. It is a text-level review, not a sandbox execution or a formal security audit, so a well-hidden payload can pass both the vetter and this checker. It cannot judge an author's true reputation beyond the public signals the report cites, and it does not re-vet skills that were updated after the report was written; a new version needs a new report and a new check.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "skill-vetter-openclaw-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
