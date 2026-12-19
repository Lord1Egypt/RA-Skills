---
name: himalaya-verification-checker
description: Use when an agent has run Himalaya (himalaya by lamelas) and its output is about to be trusted: verifies that listed, read, and searched envelopes match the account and folder actually queried, that sends and replies went to the intended recipients with the intended content, and that moves, deletes, and flag changes hit the message IDs they claimed, remembering that IDs are relative to the current folder. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside himalaya; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: himalaya
  subject-publisher: lamelas
  subject-version: 1.0.0
---

# Himalaya Verification Checker

Himalaya manages email from the terminal over IMAP and SMTP: `himalaya envelope list` and search to find mail, `himalaya message read`, `reply`, `forward`, `write`, `move`, `copy`, and `delete` to act on it, `himalaya flag add` and `remove` for state, and `himalaya template send` for direct sends, across multiple accounts selected with `--account`. Email actions reach real people and delete real records, and the document warns that message IDs are relative to the current folder. This checker confirms account, folder, ID, and content before a run is reported as done.

## What the subject claims

- `himalaya envelope list` lists INBOX by default, supports `--folder`, and paginates with `--page` and `--page-size`.
- Search runs as `himalaya envelope list from john@example.com subject meeting`, combining criteria on the envelope list.
- "Message IDs are relative to the current folder; re-list after folder changes."
- Replies support `--all` for reply-all, and sends can go through `himalaya template send` with headers in the template.
- Accounts are listed with `himalaya account list` and selected per command with `--account work`.
- Most commands support `--output json` for structured output.
- Configuration lives at `~/.config/himalaya/config.toml`, set up via `himalaya account configure`.

## Failure modes this checker watches

### Folder-relative ID collision
An ID captured in INBOX is reused after a folder change, so a read, move, or delete lands on a different message that happens to carry the same ID in the new folder. The run reports success on the wrong email.

### Wrong account
With multiple accounts configured, a command run without `--account` acts on the default account. A reply sent from the wrong identity, or a search reported from the wrong mailbox, misattributes everything it touches.

### Recipient and reply-all errors
A reply meant for the sender goes to all recipients, or a forward drops or adds a recipient, because the headers were never re-read after composing. The MML or template headers, not the agent's intention, decide who receives the mail.

### Partial list read as complete
`envelope list` returns one page. Reporting "no matching mail" or a total count from page 1 alone, without checking further pages, turns a pagination boundary into a false negative.

### Move or delete unverified
A move, copy, or delete is reported done without re-listing source and destination folders. A failed or folder-shifted operation leaves the mailbox different from the report, and a wrong delete is not recoverable from the report alone.

### Attachment mismatch
`himalaya attachment download 42` saves the attachments of the message at hand; if the ID or folder drifted, the saved files belong to another message and get forwarded as the wrong evidence.

## Procedure

1. Record each command exactly: subcommand, `--account`, `--folder`, page settings, and message IDs used. Refuse to verify actions whose account and folder context is unknown.
2. Run `himalaya account list` and confirm which account each command acted on, and that the default account matches the run's assumption.
3. Re-run `himalaya envelope list --output json` for the same folder and page range, and compare senders, subjects, and IDs against what the run reported.
4. For search claims, re-run the same `envelope list` search criteria and confirm the reported matches appear and the page range covers the claim; page through until results end before accepting a "none found" claim.
5. For each read or quoted message, re-run `himalaya message read <id>` in the same folder and compare the quoted text against the body returned.
6. For each send, reply, or forward, locate the message in the Sent folder and compare To, Cc, Subject, and body against the intended template or `-H` headers, checking reply-all scope explicitly.
7. For each move or copy, list both source and destination folders and confirm the message's presence and absence match the claim; for each delete, confirm the ID is absent and neighboring messages are intact.
8. For flag changes, re-list with `--output json` and confirm the flag state of the targeted ID.
9. For downloaded attachments, confirm the source message ID and folder, and compare file names and sizes against `himalaya message export <id> --full` MIME parts.

10. Confirm the config in use is the one at `~/.config/himalaya/config.toml`, and that no command silently fell back to a different account definition.
11. Keep the command list with the report, including folder and page context for each ID, so the run can be replayed exactly.

## Verdict form

`HIMALAYA-VERIFY: PASS` or `HIMALAYA-VERIFY: FAIL <mode> <evidence>`, with fields: account, folder, commands re-run, message IDs verified, sends confirmed in Sent.

## Worked example

An example run: an agent lists INBOX, notes message 42 as a contract, switches to the Archive folder to tidy up, and deletes ID 42 there. The checker re-lists Archive and finds its 42 was a payroll notice, while the contract still sits untouched in INBOX. Verdict: FAIL folder-relative-id-collision, evidence naming both folders and the two messages' subjects.

## Limits

This checker verifies mailbox state at check time; mail that arrives, is moved by another client, or is expunged between the run and the check can change what re-listing shows, and the verdict should note that window. It cannot recover a message deleted and expunged before the check. Whether an email should have been sent at all is a judgment outside this procedure.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "himalaya-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
