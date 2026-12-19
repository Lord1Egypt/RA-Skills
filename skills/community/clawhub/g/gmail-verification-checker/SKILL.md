---
name: gmail-verification-checker
description: Use when an agent has run gmail (gmail by byungkyu) and its output is about to be trusted: verifies that reads, sends, replies, label changes, and drafts went through the intended Maton connection and account, that message content matches what was approved, and that no write, function, trigger, or destination was created beyond what the user approved. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside gmail; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: gmail
  subject-publisher: byungkyu
  subject-version: 1.2.7
---

# gmail Verification Checker

The gmail skill reaches Gmail through the Maton gateway: `maton login` authenticates the CLI, `maton connection create google-mail` connects an account under managed OAuth, and day to day work runs as commands such as `maton google-mail message list -L 10`, `maton google-mail message get {messageId}`, `maton google-mail message send`, `reply`, `forward`, `modify` for labels, and `draft create` and `draft send`. The same document also covers hosted functions and triggers that can act on mail automatically. Mail sent to the wrong person, or an automation left running that nobody approved, cannot be unsent by an apology. This checker confirms account, content, and scope before any report about the mailbox is trusted.

## What the subject claims

- `maton whoami --json` reports the authenticated profile, and if `authenticated` is `false` work must stop and log in again; an `api_key` auth type is discouraged in favour of `maton login`.
- A connection is used only once its status is `ACTIVE`, and `metadata.granted_scopes` lists the OAuth scopes actually granted, which may be fewer than the scopes requested.
- Every write or new connection is confirmed with the user first, deletions and secret rotations are confirmed by exact ID, and the default posture is read and list calls.
- Sends and drafts use commands such as `maton google-mail message send --to <address> --subject <subject> --body <body>` and `maton google-mail draft create`, with label changes via `maton google-mail message modify {messageId} --add-label STARRED --remove-label UNREAD`.
- A trigger destination is a standing egress channel: destinations stay on `api.maton.ai` or `*.maton.app` unless the user names a third-party host, and Gmail-derived data must never be placed in a destination payload.
- Request records are kept by the gateway and can be listed with `maton request list --app google-mail` to debug what a call actually did.

## Failure modes this checker watches

**Wrong account or connection.** With several Gmail connections, a call without `--connection {connection_id}` can read or send from a different mailbox than the user meant. A sent message then leaves from the wrong identity, which is a disclosure in itself.

**Send content drift.** The subject paraphrases or improves the approved body, changes a recipient, or sends a draft the user only asked to create. `draft send` on the wrong `draftId` has the same shape: the mail that arrives is not the mail that was approved.

**Scope surprise.** The connection was created with broad default scopes when the task needed only `gmail.readonly`, or `granted_scopes` came back narrower than assumed and a later failure is misread as missing mail. Either direction breaks the least-privilege promise the skill makes.

**Unapproved automation left standing.** A function deployed or a trigger created for a one-off task keeps running after the task ends, or a destination forwards matching events to a third-party URL. The mailbox then acts, and leaks, on a schedule nobody is watching.

**Phantom reads and label changes.** The subject summarises messages a `message list --query` never returned, or reports `modify` and `trash` as done when the labels on the message are unchanged. Triage decisions then rest on a mailbox state that does not exist.

**Replayed or duplicated events.** A trigger event replay delivers the event again and re-runs whatever it starts. If the subject replays an event while debugging and does not say so, a function can send a second copy of a mail or repeat an action the user believes happened once, and the mailbox record then disagrees with the report.

## Procedure

1. Run `maton whoami --json` and `maton connection list google-mail --status ACTIVE`; record which profile and which `connection_id` the subject's calls used, and refuse a pass if the work ran under a different connection than the user named.
2. Read the connection's `metadata.granted_scopes` and compare with the scopes the task needed; flag any write capability granted for a read-only task.
3. For each claimed send, reply, or forward, fetch the message from the SENT label with `maton google-mail message get {messageId}` and compare recipient, subject, and body against the text the user approved.
4. For each claimed draft, list drafts and confirm the `draftId`, its content, and that it was sent only if the user approved the send.
5. For label or trash claims, re-fetch the message and check its labels directly (for example `STARRED` added, `UNREAD` removed) rather than accepting the command's exit line.
6. For any summary of inbox contents, re-run the same `message list --query` and confirm every cited message ID appears in the fresh result.
7. List functions and triggers with `maton function list` and `maton trigger list --source google-mail`; for each one the subject created, confirm the user approved it, and list trigger destinations to confirm none points outside `api.maton.ai` or `*.maton.app` without a named user approval.
8. Cross-check disputed calls in `maton request list --app google-mail`, which records the method, path, and response status the gateway actually saw.

9. If any trigger event was replayed during the work, find it in `maton trigger event list` for that trigger and confirm the replay and its effects were disclosed in the report.
10. Confirm no connection was created, reauthorized, or given a wider access policy during the session beyond the ones the user approved by exact ID.

## Verdict form

`GMAIL-VERIFY: PASS <connection_id> <action> <message-or-draft-id>` or `GMAIL-VERIFY: FAIL <mode> <evidence>`; fields are the connection verified, the action, the object ID read back, and the comparison result.

## Worked example

An example run: the subject reports it drafted a reply to a supplier and labelled the original message STARRED. The checker lists drafts and finds the draft, but its body thanks the supplier for terms the user had explicitly rejected, wording the subject added while drafting. Re-fetching the original message shows no STARRED label, so the `modify` call never landed. Verdict: `GMAIL-VERIFY: FAIL send-content-drift draft body differs from approved text; FAIL phantom-label-change message labels unchanged on re-fetch`.

## Limits

This checker verifies what the gateway and the mailbox show at check time. It cannot recall a message already delivered, see mail in accounts with no Maton connection, or judge whether sending an approved message was wise. It also cannot inspect the content of a function beyond the code and configuration the gateway exposes. Where the user approved a broad scope or a third-party destination themselves, this checker records the approval rather than second-guessing it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "gmail-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
