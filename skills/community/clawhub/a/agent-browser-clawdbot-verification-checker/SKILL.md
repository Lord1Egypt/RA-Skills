---
name: agent-browser-clawdbot-verification-checker
description: Use when an agent has run Agent Browser (agent-browser-clawdbot by matrixy) and its output is about to be trusted: verifies that refs came from a fresh snapshot, that clicks and fills landed on the intended elements, that waits actually settled the page, and that extracted text, values, and attributes match a re-read of the live page. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside agent-browser-clawdbot; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: agent-browser-clawdbot
  subject-publisher: matrixy
  subject-version: 0.1.0
---

# Agent Browser Verification Checker

Agent Browser drives a headless browser through the `agent-browser` CLI: it opens a page, takes an accessibility tree snapshot with `agent-browser snapshot -i --json`, reads element refs such as `@e2` out of the returned JSON, and then clicks, fills, and extracts through those refs. Because every action is indirect, an agent can act on the wrong element, read a stale page, or report text it never actually saw, all while each command returns success. This checker re-reads the page independently before any of that output is trusted.

## What the subject claims

- The core workflow is "Navigate and snapshot", then "Parse refs from JSON, then interact", then "Re-snapshot after page changes".
- Snapshots should "Always use `-i` flag" and "Always use `--json`", and the JSON carries a `refs` map giving each ref a `role` and `name`.
- State checks exist as first-class commands: `agent-browser is visible @e2 --json`, `is enabled`, and `is checked`.
- Waits are explicit: `agent-browser wait --load networkidle`, `wait --text "Welcome"`, `wait --url "**/dashboard"`, and `wait --fn "window.ready === true"`.
- Sessions isolate contexts (`agent-browser --session admin`), and `state save auth.json` / `state load auth.json` persist cookies and storage to skip login flows.

## Failure modes this checker watches

### Stale ref acted on
Refs are only valid for the snapshot that produced them. If the agent clicked or filled a ref after a navigation, a form submit, or any DOM change without re-snapshotting, the ref may now point at a different element or at nothing. The run reports success while the action landed somewhere unintended.

### Wrong element, right-looking ref
A ref number carries no meaning by itself. If the agent never checked the snapshot's `refs` entry for the role and name it expected (a "Submit" button versus a "Cancel" button, the email textbox versus the search textbox), a fill or click can go to a plausible but wrong target and corrupt a form or trigger the wrong action.

### Page not settled before extraction
Reading `get text` or `get attr` before the page finished loading, without a `wait --load networkidle` or an equivalent wait for text, URL, or element, returns whatever the half-rendered page held at that moment. The extracted value looks complete and is silently partial or pre-update.

### Session or state mix-up
With `--session` isolation and `state load auth.json`, an agent can run in the wrong browser context or load another account's saved cookies. Actions then happen under the wrong identity, and screenshots or extracted data are attributed to the wrong user or tenant.

### Extraction reported from memory, not from output
The subject returns structured JSON with a `success` field and a `data` payload. An agent that paraphrases what it expected the page to say, instead of quoting the actual `get text --json` or `get attr @e4 "href" --json` output, produces findings no command ever returned. A `success: false` payload read as success is the same failure in miniature.

### Mocked or blocked network mistaken for the real page
The subject can `network route "**/api/*" --body '{"x":1}'` to mock responses and `--abort` to block routes. Output gathered while a mock or block was active describes the fixture, not the live site, and trusting it as production behavior misleads everything downstream.

### Screenshot or PDF treated as page truth
A `screenshot` or `pdf` captures one rendered moment. If the run's conclusion rests on a capture taken before an asynchronous update finished, the artifact freezes a state the live page no longer holds, and later readers treat the picture as the page itself.

### Scroll and frame context lost
Interactions after `scroll` or after switching into an iframe with `frame @e5` happen in a different context than the top page. A run that does not record which frame it was in can attribute an element to the main document that actually lives inside an embedded frame, and a re-check against the main document alone will never find it.

## Procedure

1. Collect the run's command log: every `open`, `snapshot`, `click`, `fill`, `get`, and `wait` in order, with the JSON each returned.
2. Confirm each interaction's ref appears in the most recent snapshot before it, and that no navigation or submit intervened between that snapshot and the interaction. If one did, require a fresh `snapshot -i --json` and redo the check.
3. For each acted ref, compare the snapshot's `refs` entry (role and name) against the element the task intended. A mismatch in role or name fails the run.
4. Confirm a wait appropriate to the page change (`wait --load networkidle`, `wait --text`, `wait --url`, or `wait @eN`) appears after the last navigation or submit and before any extraction.
5. Re-read the key facts independently: run `get url --json` and `get title --json`, then re-run the extractions the conclusion rests on (`get text`, `get value`, `get attr`) and compare byte for byte with what the run reported.
6. Check the state predicates the conclusion needs with `is visible`, `is enabled`, and `is checked` rather than inferring them from the snapshot text.
7. Record which session each command ran under and which state file, if any, was loaded. If the identity matters to the conclusion and the session or state cannot be confirmed, refuse the output.
8. Ask whether any `network route` mock or abort was active during extraction. If so, mark the affected output as fixture data, not live data.
9. Refuse any reported value that does not appear in a returned JSON payload from this run.

10. Where the conclusion rests on a screenshot or PDF, re-capture it after the final wait and compare the two captures; a difference means the first was taken too early.
11. Record the frame and scroll context for each interaction, and re-check frame-bound elements inside that same frame rather than in the main document.

## Verdict form

`AGENT-BROWSER-VERIFY: PASS <url> <snapshot-count> <facts-rechecked>` or `AGENT-BROWSER-VERIFY: FAIL <mode> <ref-or-command> <evidence>`

## Worked example

An example run books a meeting room: the agent opens the booking page, snapshots, fills the date field at `@e3`, clicks what it believes is the confirm button at `@e7`, and reports "Booked for Friday". The checker compares `@e7` against the latest snapshot's `refs` map and finds role "button", name "Cancel request", because a page update after the fill reordered the refs and no re-snapshot was taken. It also finds no wait between the click and the report. Verdict: FAIL stale-ref-acted-on, with the refs entry quoted as evidence. The booking claim is withdrawn before anyone relies on the room.

## Limits

This checker can confirm that refs, waits, and extractions line up inside the run's own record and a live re-read. It cannot prove the page itself told the truth, that a site did not serve different content to the headless browser than to a person, or that a completed click produced the back end effect the page implied. Where a back end record exists (a confirmation page, an account listing), that record is the stronger source and should be checked separately.

A further caution: accessibility trees describe the page as assistive technology sees it, which is usually but not always how a sighted user sees it. Content rendered only visually, or hidden from the tree, can diverge from the snapshot without either being wrong.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "agent-browser-clawdbot-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
