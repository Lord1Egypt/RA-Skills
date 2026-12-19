---
name: trello-verification-checker
description: Use when an agent has run Trello (trello by steipete) and its output is about to be trusted: verifies that claimed board, list, and card reads and writes match the live Trello state through the REST API, and that creates, moves, comments, and archives landed on the intended objects. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside trello; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: trello
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Trello Verification Checker

The Trello skill manages boards, lists, and cards by calling the Trello REST API with curl and shaping the JSON with jq. It lists boards through `/1/members/me/boards`, lists and cards through `/1/boards/{boardId}/lists` and `/1/lists/{listId}/cards`, and writes with POST and PUT calls: create a card, move a card by setting `idList`, comment through `/1/cards/{cardId}/actions/comments`, and archive by setting `closed=true`. Every one of those calls is fire and forget from the reader's side: curl prints a response and the agent reports success. Whether the card actually landed on the right list, on the right board, is a separate fact, and this checker reads it back.

## What the subject claims

- Boards are listed with `curl -s "https://api.trello.com/1/members/me/boards?key=$TRELLO_API_KEY&token=$TRELLO_TOKEN"` piped to jq projecting name and id.
- A card is created by POST to `/1/cards` with `idList`, `name`, and `desc` form fields.
- A card is moved by PUT to `/1/cards/{cardId}` with the new `idList`, and archived by PUT with `closed=true`.
- Comments are added by POST to `/1/cards/{cardId}/actions/comments` with a `text` field.
- "Board/List/Card IDs can be found in the Trello URL or via the list commands", and the stated rate limits are "300 requests per 10 seconds per API key; 100 requests per 10 seconds per token".
- The document warns that the API key and token "provide full access to your Trello account" and must be kept secret.

## Failure modes this checker watches

**Right name, wrong board.** Board and list names repeat across workspaces and projects. A card created by resolving a name informally can land on a same named list on the wrong board, and the report still reads correctly because the name matches. Only the IDs tell the truth.

**Silent write failure read as success.** The skill's commands use `curl -s`, which suppresses progress and error output, and none of the examples check the HTTP status. A rejected call, an expired token, or a rate limit response can be reported as a completed create or move when nothing changed.

**Stale ID after a move or archive.** A card's list membership changes when it moves, and an archived card disappears from list reads. A follow up comment or second move aimed at a remembered state can hit the wrong context, or fail against an archived card while the report claims the thread was updated.

**Duplicate creates on retry.** If a create call times out and the agent retries without checking, two identical cards appear. Boards quietly accumulate twins, and later readers cannot tell which one carries the real discussion.

**Credential exposure in output.** Because every command embeds `key` and `token` in the URL, any quoted command line, log, or transcript the agent produces can carry full account credentials. A verification report that reproduces the curl command verbatim leaks the account it was checking.

**Partial batch reported as complete.** A sequence of creates or moves can succeed for most items and fail for a few, through a rate limit or a bad ID midway. A summary that reports the batch as done, without per item read back, hides exactly the items the user will go looking for.

## Procedure

1. For every claimed read, re-run the matching list call yourself (boards, lists in board, cards in list) and compare names and IDs against the report. Names alone never settle identity; IDs do.
2. For every claimed create, fetch the target list's cards and confirm exactly one card exists with the claimed name, description, and a fresh ID. Two matches means a duplicate create; zero means the write never landed.
3. For every claimed move, fetch the card directly and confirm its current `idList` equals the destination list ID from the claim, and that the destination list belongs to the claimed board.
4. For every claimed comment, read the card's actions and confirm the comment text and author appear. For every claimed archive, confirm the card reads back with `closed` true.
5. Check the write responses where they survive: a Trello error body or a non 200 status in the transcript contradicts any success claim built on that call, regardless of what the summary says.
6. Scan the agent's report and any quoted commands for the literal API key or token values. Their presence anywhere in the output is a failure on its own.
7. Refuse success claims for batches large enough to approach the stated rate limits unless the report shows the pacing or the read back confirms every item individually.

8. Where the report covers a board summary, recount the cards per list from your own list calls and compare totals with the report's totals, not just its examples.
9. Confirm the report identifies objects by ID at least once for every write it claims, so a later reader can re-run this check without guessing which same named object was meant.

## Verdict form

`TRELLO-VERIFY: PASS` or `TRELLO-VERIFY: FAIL <mode> <evidence>`, with fields: boards and lists reconciled by ID, creates, moves, comments, and archives each read back, credential exposure check, and the evidence for any failure.

## Worked example

An example run: an agent reports it created a card called "Renew vendor contract" on the Operations board's To Do list and moved last week's card to Done. The checker lists the cards in the To Do list ID from the report and finds no such card; a board wide search finds it on a different board that also has a To Do list, created against the wrong `idList`. The moved card reads back correctly. Verdict: FAIL right name, wrong board, evidence being the two board IDs and the card's actual `idList`. The summary is corrected before anyone plans around the phantom card.

The example shows why names are never enough on a shared board.
Boards accumulate twins over time: two projects, two To Do lists,
two cards with the same title. Every claim this checker passes is
anchored to an ID that was read back from the API after the write,
so the next person can find the exact object the report means.

## Limits

This checker verifies state at read back time; it cannot reconstruct who changed a card between the subject's write and the check, and Trello's own activity log is the authority for that history. It also cannot verify intent, only placement: a card on the intended list with the intended text passes, even if the task described was the wrong task to create.

It also cannot verify that a card's description captures what the user
meant, only that the text on the card matches the text in the claim.
Concurrent edits by other people or automations can change state
between the subject's action and this check; where the read back
differs, the checker reports the current state and the discrepancy,
without assuming which side moved.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "trello-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
