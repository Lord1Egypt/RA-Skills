---
name: imap-smtp-email-verification-checker
description: Use when an agent has run imap-smtp-email (imap-smtp-email by gzlicanyi) and its output is about to be trusted: verifies that check and search results respect the documented meta fields including truncated and fallbackUsed, that fetches and downloads match the UID and mailbox queried, that sends went to the intended recipients from the intended account, and that mark-read state changes actually took effect. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside imap-smtp-email; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: imap-smtp-email
  subject-publisher: gzlicanyi
  subject-version: 0.0.19
---

# imap-smtp-email Verification Checker

imap-smtp-email reads and sends mail through two Node scripts: `node scripts/imap.js` with check, fetch, download, search, mark-read, mark-unread, list-mailboxes, and list-accounts commands, and `node scripts/smtp.js` with send and test. It supports multiple accounts selected with `--account <name>`, provider presets such as Gmail and the NetEase services, and configuration in `~/.config/mail-skills/.env` with legacy fallback paths. Its search and check outputs carry a `meta` object that honestly reports scope and truncation. The failures that matter are acting on a search that silently covered only part of the mailbox, fetching the wrong UID, or sending from the wrong account, so this checker reads the meta and re-runs the queries before the output counts.

## What the subject claims

- Search output is an object with `results` and `meta`, where meta carries `fallbackUsed`, `provider`, `scope`, `scanned`, `matched`, `returned`, and `truncated`.
- For NetEase accounts (163, 126, 188, yeah.net), text SEARCH is filtered client-side, and a `--from` or `--subject` search without a date or flag scope scans "only the most recent 200 messages" with `meta.truncated=true`.
- Check output has the same shape as search, and for check "`meta.fallbackUsed` is always `false`."
- Accounts are selected with `--account <name>` before the command; without it, the default unprefixed account is used, and account names are case-insensitive with uppercase prefixes in the config.
- The config file holds credentials with "`600` permissions (owner read/write only)".
- Gmail requires an App Password because the regular password is rejected, and 163.com requires an authorization code.
- File access is whitelisted through `ALLOWED_READ_DIRS` and `ALLOWED_WRITE_DIRS`.

## Failure modes this checker watches

### Truncated search read as exhaustive
A NetEase `--from` search scanned only the most recent 200 messages and set `meta.truncated=true`, yet the agent reports "no such email exists." The negative claim covers a mailbox the search never fully read.

### Wrong account in effect
A command runs without `--account`, or with a differently cased or misspelled name, and silently acts on the default account. Reads are attributed to the wrong mailbox and sends leave from the wrong identity.

### UID and mailbox drift
Fetch and download key on UID within a mailbox. Quoting a message fetched from INBOX as if it came from another mailbox, or acting on a UID recorded before a mailbox switch, attaches the content or attachments to the wrong context.

### Send scope errors
The send command accepts comma-separated `--to`, `--cc`, and `--bcc`, plus `--attach` files and a `--from` override. A report that does not recheck the actual recipient lists and attachments can hide an extra recipient or a missing file on mail that has already left.

### Meta fields ignored or misread
The run's own output states `scanned`, `matched`, and `returned`. A summary that reports matched as returned, or ignores `fallbackUsed`, overstates what was actually delivered to the agent.

### Mark-read side effects unconfirmed
Marking messages read or unread changes state other clients and people rely on. Reporting the change without re-checking leaves the mailbox different from the report, and an over-broad UID list can flip messages never named in the task.

## Procedure

1. Record each command exactly: script, `--account` value, command, filters, limits, mailbox, and UIDs. Refuse to verify output whose account context is unknown.
2. Run `node scripts/imap.js list-accounts` and confirm the account each command acted on matches the intended one, including which account is the unprefixed default.
3. For every check or search result relied on, read its `meta` object: confirm `truncated` is false, or qualify any negative claim with the `scanned` count; confirm `returned` equals the number of results actually reported, and note `fallbackUsed`.
4. For NetEase accounts, treat any `--from` or `--subject` search without `--recent` or `--since` as scoped to the recent 200 by default; re-run with a date scope before accepting an absence claim.
5. For each fetched message quoted, re-run `fetch <uid>` with the same `--mailbox` and compare sender, subject, and body against the quote.
6. For downloads, confirm the files on disk came from the stated UID and mailbox, and that their directory sits inside `ALLOWED_WRITE_DIRS`.
7. For each send, re-read the command's `--to`, `--cc`, `--bcc`, `--attach`, and `--from` values against the task's intent, and confirm the sent message in the account's Sent mailbox where the provider keeps one.
8. For mark-read and mark-unread runs, re-run a search with `--seen` or `--unseen` over the same UID set and confirm each message's state matches the claim, and no UID outside the set changed.
9. Check the active config file's permissions are 600, and note which config path (shared or legacy) the run actually used; never print credential values in the verdict.

10. For searches sorted by date, confirm the `--sort date` mode was used where the mailbox holds copied or backdated mail, since the default UID sort can misorder those.
11. Keep each command and its full meta object with the report, so the scope of every search can be audited later without re-running it.

## Verdict form

`IMAP-SMTP-EMAIL-VERIFY: PASS` or `IMAP-SMTP-EMAIL-VERIFY: FAIL <mode> <evidence>`, with fields: account, commands re-run, meta values checked (scanned, matched, returned, truncated), sends confirmed, state changes confirmed.

## Worked example

An example run: an agent searches a 163.com mailbox with `--from auditor@example.com`, gets zero results, and reports that the auditor never wrote. The checker reads the run's meta, which shows scanned 200 and truncated true, then re-runs the search with `--since` set a year back and finds three messages from that sender. Verdict: FAIL truncated-search, evidence naming the meta values and the widened search that found the mail.

## Limits

This checker verifies against the live mailbox at check time; mail delivered, moved, or deleted between the run and the check can change results, and the verdict should note that window. It cannot verify the contents of a sent message on providers that do not retain a Sent copy, beyond the send command's own record. Credential handling is checked for file permissions and config path only; secret values are never inspected or reported.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "imap-smtp-email-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
