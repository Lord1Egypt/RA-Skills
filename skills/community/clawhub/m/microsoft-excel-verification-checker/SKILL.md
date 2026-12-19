---
name: microsoft-excel-verification-checker
description: Use when an agent has run Microsoft Excel (microsoft-excel by byungkyu) and its output is about to be trusted: verifies that reads and writes went through the intended Maton connection to the named workbook, worksheet, and range, that every write had explicit user approval, and that no access policy, scope, or destination was widened along the way. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside microsoft-excel; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: microsoft-excel
  subject-publisher: byungkyu
  subject-version: 1.2.8
---
# Microsoft Excel Verification Checker

Microsoft Excel, in this skill, is a managed OAuth integration run through the `maton` CLI. It reads and
writes workbooks, worksheets, ranges, tables, and charts stored in OneDrive or SharePoint, using calls
such as `maton api '/microsoft-excel/v1.0/me/drive'` and range reads in A1 notation. It also documents
the wider Maton machinery around that connection, including hosted functions, triggers, destinations, and
account settings. Because a single call can change live business data, and because the connection can
reach any file the authorization allows, its output needs independent verification before the numbers or
the change count.

## What the subject claims

- Calls run through the `maton` CLI with OAuth login, or over raw HTTP with a Maton API key where the CLI
   cannot be installed, and every call is authenticated as the user's connection.
- The default posture is read and list calls first, and every write or new connection is confirmed with
   the user before it runs.
- Workbook access works by file ID (`/drive/items/{file-id}/workbook/...`) or by file path
   (`/drive/root:/{path}:/workbook/...`), ranges use A1 notation, and only `.xlsx` files are supported,
   not legacy `.xls`.
- A connection's access policy limits which endpoints it may call, a call must match an allow rule and no
   deny rule, and widening that policy needs the user's specific request.
- Sessions created with `createSession` improve performance for multiple operations and expire after
   about 5 minutes when persistent or about 7 minutes when non-persistent.
- Deleting a connection is irreversible, revokes the stored authorization, and stops any automation still
   pointing at that connection_id.

## Failure modes this checker watches

**Wrong workbook or wrong connection.** With several connections or similar file names, a read or write
can land on the wrong account or the wrong workbook while looking successful. The checker treats an
unverified connection_id and file path as no verification at all, because the values returned may belong
to someone else's sheet.

**Unapproved write presented as routine.** The subject requires explicit approval before any POST, PUT,
PATCH, or DELETE. A run that updated a range, added a table row, or cleared a range without a recorded
approval has crossed the skill's own central rule, even if the data change itself was correct.

**Scope and policy creep.** The connection reaches any file in OneDrive and SharePoint that its
authorization allows, not only workbooks. A run that listed or opened unrelated documents, accepted
broader OAuth scopes for convenience, or removed deny rules has expanded access beyond the task, and that
expansion persists after the task ends.

**Stale session or stale readback.** Sessions expire in minutes, and a write reported from memory rather
than read back can hide a failed or partial update. Trusting the agent's summary instead of a fresh range
read risks acting on values the workbook does not actually hold.

**Automation left running.** Functions, triggers, and destinations turn a one-off call into standing
automation, and a destination is a persistent forwarding channel. A run that created a trigger or
destination without its own approval, or left a finished function deployed, leaves egress and writes
running after everyone stopped watching.

**Credential exposure.** The skill is explicit that the stored credential should never surface, be
printed, or be placed in destination headers. Any transcript, log, or file from the run that contains a
token value, or a raw response dumped with personal data, fails on handling alone.

## Procedure

1. Identify the exact connection used. Run `maton connection list microsoft-excel --status ACTIVE` and
   `maton whoami --json`, and confirm the connection_id in the run matches the account the user intended.
2. Re-read the target before trusting any reported value. Use the same path-based or ID-based workbook
   address and the same range address in A1 notation, and compare the returned `values`, `formulas`, and
   `text` fields cell by cell with what the run reported.
3. For every write in the run, find its approval. Match each POST, PUT, PATCH, or DELETE call to a user
   confirmation naming the target resource, the payload, and the intended effect. A write with no
   matching approval is a fail, not a footnote.
4. Check the blast radius. Confirm the run touched only the workbooks the task named, and list worksheets
   and tables after the run to confirm no extra sheet, table, or chart appeared.
5. Inspect the connection's access policy with `maton connection get {connection_id}`. Confirm it was not
   widened during the run, and that `access_policy` still matches what the user set.
6. Check for standing automation. List functions and triggers created or changed during the run, list
   trigger destinations, and confirm each one had its own approval and that destinations stay on
   `api.maton.ai` or `*.maton.app` unless the user named another host.
7. Use the request record to settle disputes. Filter `maton request list --app microsoft-excel` for the
   run window and confirm the methods, paths, and status codes match the run's own account, including any
   403 policy blocks it may have tried to work around.
8. Scan the run's outputs and logs for credential values, raw response dumps, or personal data beyond the
   fields the task needed. Refuse the output if any are present.

## Verdict form

`MICROSOFT-EXCEL-VERIFY: PASS` or `MICROSOFT-EXCEL-VERIFY: FAIL <mode> <evidence>`, with fields:
   connection_id checked, workbook path or file ID, range or resource read back, writes matched to
   approvals (count), access policy unchanged (yes or no), standing automation found, and the evidence
   for any fail.

## Worked example

An example run: an agent reports it updated range A1:B2 of a budget workbook with new totals and added a
row to Table1. The checker re-reads the same range through the named connection and finds the values
match, then checks approvals and finds the range update was approved but the table row addition was never
put to the user. It also lists triggers and finds none. Verdict: FAIL unapproved write, evidence being
the POST to the Table1 rows endpoint with no matching confirmation in the run record. The data may be
right; the run still does not pass.

## Limits

This checker can verify which connection, workbook, and range a run used, and whether its calls match the
approvals and policy on record. It cannot judge whether the numbers written were the right business
numbers, only that they are the numbers now in the sheet. It cannot see approvals given outside the run
record it is handed, and it cannot audit what Microsoft Graph or Maton did internally beyond the request
records they expose.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "microsoft-excel-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
