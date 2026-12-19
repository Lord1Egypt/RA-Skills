---
name: getnote-verification-checker
description: Use when an agent has run 得到大脑 (getnote by iswalle) and its output is about to be trusted: it verifies that claimed saves, searches, and organization were confirmed against real note IDs, note URLs, exit codes, and success fields from the official getnote CLI, and that asynchronous generation was awaited rather than reported as done. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside getnote; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: getnote
  subject-publisher: iswalle
  subject-version: 2.9.0
---

# 得到大脑 Verification Checker

The getnote skill connects an agent to the user's GetNote account through the official `getnote` CLI. It authorizes in the browser, diagnoses the connection with `getnote doctor -o json`, and then saves, searches, reads, organizes, tags, and shares real notes, always working from real string note IDs and returned `note_url` values, with machine calls made as `-o json` and judged by exit code plus the `success` field. Because every answer it gives is a claim about a remote account the user cannot see directly, a fabricated ID, a premature completion claim, or a summary standing in for the original text passes unnoticed unless someone checks. This checker holds each reported result against the CLI evidence the skill itself defines.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- A connection counts as established only when `getnote doctor -o json` exits 0 with `diagnostics_completed=true` and `ready=true`; a `status=degraded` result carries non-blocking warnings that must be stated.
- A successful save returns the real title, a string note ID, and an openable `note_url`; link or image saves that are still generating must be waited on, and a timeout is reported as still processing, never as completion.
- Machine calls use `-o json`, and success is read from `success=true` plus the domain result fields, while failures are read from `error.code/message/reason/retryable` and the optional `request_id`.
- Notes still generating (a `generation_status` other than `completed`) may have empty or half content and must not be presented as final.
- Search and list output uses `display_title` and real links for locating; `summary` and `preview` fields locate a note and must not stand in for its full text, and duplicate snippets sharing one `note_id` are deduplicated.
- IDs are always passed as strings exactly as returned, and links are only the real returned values, never assembled from a guessed domain.
- Destructive or wide operations (delete, overwrite, replacing all tags, public sharing, bulk removal) require confirmation first, and write results that are uncertain must be re-queried rather than blindly repeated.

## Failure modes this checker watches

**Submitted reported as completed.** A link or image save is asynchronous. Reporting the note as saved when the CLI has only accepted the submission gives the user a title and a link that may resolve to a half-generated or failed note.

**Invented or reassembled identifiers.** A `note_id` recalled from an earlier session, or a `note_url` assembled from a pattern, looks exactly like a real one in a chat reply. The user clicks through to nothing, or worse, to a different note, and trusts the reply less each time it happens.

**Preview quoted as the original text.** Search snippets and list previews are for locating. Quoting one as the note's actual words, or citing a number or date from a snippet, puts words in the record that the note may never have contained.

**Success declared over a failed call.** A nonzero exit code, or `success` absent or false, means the operation did not fully complete. Batch operations can partially succeed; reporting the whole batch as done hides the failed IDs inside a reassuring summary.

**Generation-in-progress content treated as final.** A note whose `generation_status` is not `completed` may return empty or partial `content`. Summarizing that partial body as the note's content manufactures a confident answer from half a document.

**Confirmation skipped on destructive work.** Deletes, tag replacement, and public sharing change the account irreversibly or expose private material. Running them without the required confirmation because the intent seemed clear is the failure the confirmation rule exists to prevent.

**Quota and capability assumed instead of checked.** The skill states quota is read from `getnote quota -o json` and that several features depend on CLI version plus server-declared capabilities. An agent that assumes a capability from the CLI version alone, or guesses at remaining quota, can promise a batch read or an upload the service then refuses mid-task.

## Procedure

1. For connection claims, require the `getnote doctor -o json` evidence: exit code 0, `diagnostics_completed=true`, `ready=true`. A degraded status must appear in the report with its warnings.
2. For every save claim, demand the triple the skill defines: real title, string `note_id`, and returned `note_url`. Any element missing or reconstructed fails the claim.
3. Check the generation state: if the note carried a `generation_status` other than `completed` at last read, confirm a later read showed `completed` before any content from it was quoted.
4. Match each reported operation to its CLI result: exit code, `success` field, and the domain fields. For batches, reconcile the succeeded count and the failed ID list against the reply given to the user.
5. For quoted text, numbers, or dates, trace each one to a body or section read of the actual note, not to a search snippet, `summary`, or `preview`. Untraceable quotes fail.
6. Confirm IDs in follow-up calls are the exact strings returned earlier, character for character, and that no link was assembled by hand.
7. For deletes, overwrites, full tag replacement, public shares, and bulk moves, look for the confirmation step in the run record before the command. Absent confirmation, the operation fails the check regardless of outcome.
8. For uncertain writes, confirm the agent re-queried the original task or recent results instead of repeating the create.
9. For failures reported to the user, confirm the reply carried the real reason and the `request_id` where one was returned, with no credential material exposed.
10. Where a feature depends on a CLI version or a server capability declaration, confirm the run checked the actual capability evidence rather than assuming it from the version number.
11. Refuse to pass any result whose CLI evidence (exit code, success field, returned IDs) cannot be produced.

## Verdict form

`GETNOTE-VERIFY: PASS` or `GETNOTE-VERIFY: FAIL <mode> <evidence>` with fields: operation checked, CLI exit code and success field, note_id and note_url as returned, generation_status at final read, quote trace result, batch reconciliation (succeeded and failed IDs), and confirmation evidence for destructive operations.

## Worked example

An agent saves a web link for the user and replies with a title, an ID, and a link, saying the note is ready. The checker asks for the final read and finds the note's `generation_status` still shows it generating, with `content` empty; the reply had presented the save as finished and even summarized points the note does not yet contain. The verdict is `GETNOTE-VERIFY: FAIL submitted-as-completed generation_status not completed at report time, content empty, summary untraceable to note body`. The agent waits for completion, re-reads the note, and only then reports it as saved.


The corrected reply carries the same title, ID, and link, but now each one traces to a completed CLI result, and the summary the user reads was drawn from the finished note body rather than from expectation.

## Limits

This checker verifies claims against the CLI's own returned evidence; it cannot independently audit the GetNote service itself. If the agent did not retain command outputs, some checks reduce to re-running read-only queries, which reflect the account now rather than at the moment of the original claim. It cannot judge whether saving or organizing a note was a good idea, only whether what was reported matches what the CLI returned.


It also cannot verify content the account holder deleted or changed between the original operation and the check; its evidence window is the CLI record and the account's current state.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "getnote-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
