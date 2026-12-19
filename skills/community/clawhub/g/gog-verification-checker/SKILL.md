---
name: gog-verification-checker
description: Use when an agent has run Gog (gog by steipete) and its output is about to be trusted: it verifies that work done through the gog CLI across Gmail, Calendar, Drive, Contacts, Sheets, and Docs acted on the intended account and object, that sheet writes landed in the stated range with the stated values, and that mail was sent only after the confirmation the subject requires. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside gog; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: gog
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Gog Verification Checker

Gog is a Google Workspace CLI covering Gmail, Calendar, Drive, Contacts, Sheets, and Docs, authorised once through `gog auth credentials` and `gog auth add`, with the account selectable through the GOG_ACCOUNT environment variable. It searches and sends mail, lists calendar events, searches Drive, reads and writes Sheets ranges with `--values-json`, and exports or cats Docs, preferring `--json` and `--no-input` for scripting. Because one mistyped sheet ID, range, or account silently acts on real data in a real account, gog output and gog writes both need checking against the account and object they claim to concern.

Re-reads should use the same read commands the subject itself offers, so the check stays inside the authorised account and touches nothing it does not need. A checker that writes test values into a live sheet to prove a point has become part of the problem.

## What the subject claims

- Setup is a one-time OAuth flow: `gog auth credentials /path/to/client_secret.json`, then `gog auth add you@gmail.com --services gmail,calendar,drive,contacts,sheets,docs`, with accounts listed by `gog auth list`.
- Gmail search and send are `gog gmail search 'newer_than:7d' --max 10` and `gog gmail send --to ... --subject ... --body ...`, and the notes say to confirm before sending mail or creating events.
- Sheets reads and writes are range-exact: `gog sheets get <sheetId> "Tab!A1:D10" --json`, update with `--values-json` and `--input USER_ENTERED`, append with `--insert INSERT_ROWS`, and clear with `gog sheets clear <sheetId> "Tab!A2:Z"`.
- Docs supports export, cat, and copy, and in-place edits are explicitly not in gog; they require a Docs API client.
- For scripting, prefer `--json` plus `--no-input`, and set GOG_ACCOUNT to avoid repeating `--account` on every call.

## Failure modes this checker watches

### 1. Wrong account acted on

With several authorised accounts, a missing GOG_ACCOUNT or `--account` flag can search or send from a different mailbox than the one named in the report. The work looks done, and the person who should have received the mail never does.

### 2. Sheet write landed in the wrong range or tab

Ranges are free text, so an update aimed at Tab A1:B2 can land on the wrong tab or off by a row, overwriting live figures while the reported range reads correctly. A clear issued against a wider range than intended destroys data the task never mentioned.

### 3. Values interpreted differently than reported

Sheets update with `--input USER_ENTERED` parses values as if typed, so dates, percentages, and formulas can be transformed on entry. A report quoting the submitted JSON is not evidence of what the cells now hold.

### 4. Mail sent without the required confirmation

The subject's own notes say to confirm before sending mail or creating events. A send executed as a side effect of a search-and-report task, with no confirmation in the record, is an outward act nobody approved.

### 5. Search result treated as the full mailbox

`gog gmail search --max 10` returns at most ten matches. Reporting that no other messages exist, or counting matches as a total, turns a capped sample into a false statement about the mailbox.

### 6. Docs edit claimed through a tool that cannot do it

Gog exports and cats Docs but does not edit them in place. A report claiming a document was edited via gog means either nothing changed, or a different, undisclosed route was used and the document state is unknown.

## Procedure

1. Run `gog auth list` and confirm the account that acted is the account named in the report, checking GOG_ACCOUNT or the `--account` flag used on the commands.
2. For any sheet write, re-read the exact range with `gog sheets get <sheetId> "<range>" --json` and compare cell by cell with the intended values, including the tab name.
3. For a clear or a wide update, read the ranges adjacent to the target as well, and confirm no cells outside the stated range changed or vanished.
4. For sent mail, search the account for the message by recipient and subject with `gog gmail search`, and confirm it exists in the intended account with the stated subject and body.
5. Look for the confirmation step in the record before any send or event creation. No confirmation, no pass.
6. For search-based conclusions, note the `--max` value used and re-run with a larger cap before accepting any claim about totals or absence.
7. For a Docs claim, verify by `gog docs cat <docId>` or an export, and fail any claim of an in-place gog edit.
8. For calendar conclusions, re-list events for the stated calendarId and time window with `gog calendar events` and compare times in the stated timezone.

## Verdict form

`GOG-VERIFY: PASS` or `GOG-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: an agent reports updating a budget sheet, range Tab A1:B2, with two new figures. The checker re-reads that range with `gog sheets get --json` and finds the old figures still there, then finds the new figures one tab over, written to a tab with a similar name. It fails under mode 2, and the stray write is reverted before the numbers are quoted anywhere.

## Limits

This checker can re-read the same Google Workspace objects the subject acted on, subject to the checker's own authorised account. It cannot recover the prior state of a cell that was overwritten without a version history check, and it cannot verify objects in accounts it has no access to.

It also cannot tell whether the content of a message or a sheet was the right content for the human purpose behind it, only whether what landed matches what was reported. A perfectly verified send can still be the wrong email, and that judgement stays with the person who asked for it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "gog-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
