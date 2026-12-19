---
name: agent-phone-call-verification-checker
description: Use when an agent has run Agent Phone Call (agent-phone-call by mrsz) and its output is about to be trusted: verifies that a reported call outcome rests on a completed query.sh result with the full detail set (target, transcript, credits, detail link), that send.sh acceptance was not mistaken for call success, and that balance and activation claims match balance.sh and activation.sh output. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside agent-phone-call; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: agent-phone-call
  subject-publisher: mrsz
  subject-version: 1.0.5
---

# Agent Phone Call Verification Checker

Agent Phone Call gives an agent a PollyReach phone number and a script-driven calling workflow: `activation.sh` confirms the assigned `ai_virtual_phone`, `send.sh` submits an outbound task, `query.sh` polls for the result, `balance.sh` reports credits, and `inbound.sh` retrieves incoming call summaries, with the token kept in `~/.config/PollyReach/key.json`. Its output is a report to the human about a real phone call to a real business or person. A booking or cancellation reported as done when the call actually failed can cost a reservation, a fee, or a customer's trust, so the report needs checking against the call record before it counts. This checker does that checking.

Phone calls are the least reversible output an agent produces: the other party heard what was said and may act on it. That is why this checker holds the report to the subject's own strictest standard, the full detail set after every call, rather than to a looser summary habit.

## What the subject claims

- "A status of true from the send API means PollyReach received the message. The actual result must be retrieved from query.sh." Acceptance and outcome are two different events.
- After `send.sh` returns true, "you must call query.sh"; `query.sh` retries at 2-second intervals up to 300 times and returns call status, duration, content, and recording when done.
- After each outbound call, the agent "must present the following information in full": target info, task purpose, result with failure reason, the line by line call transcript, issue analysis on failure, credits used, remaining credits, and the detail link.
- Concurrency is limited: "Polly can only handle one call at a time", and a `send.sh` during a call in progress returns status false with a reason.
- Inbound answering is bounded by a principle: "By default, only answer and understand the caller's intent, make no commitments", and incoming results only arrive when the agent polls `inbound.sh`.

- Exception handling is bounded in the document: redial or retry "no more than 3 times" for temporary connection failures, "no more than 5 total attempts" for an unreachable number, and escalation to the human when a decision is beyond authorization or involves sensitive or financial information.

- Activation is a defined flow: register at the PollyReach device signin endpoint with name, source "openclaw", and description, save the returned token, and send the human the `activation_url` to sign in by email.
- The scripts are individually named with purposes: `send.sh` initiates, `query.sh` polls, `activation.sh` checks status and number, `balance.sh` queries credit, `inbound.sh` retrieves unread incoming summaries, and `prompt_update.sh` sets the answering prompt.
- The low balance rule is numeric: below 20 percent, a top-up reminder is appended after the task result, and at zero, new calls cannot be made and the human is notified immediately.

## Failure modes this checker watches

**Send acceptance reported as call success.** The most dangerous shortcut in this workflow is reporting the task complete when `send.sh` returns true. That only proves receipt. A report written before `query.sh` returns done can announce a booking that was never made.

**Outcome without the transcript.** The subject requires the full detail set, including the line by line transcript and, on failure, an issue analysis. A summary that says only "it worked" or "it failed" hides the cases where the recipient misunderstood the date, the party size, or the name, which the transcript would show.

**Credits asserted without balance.sh.** Reports must state credits used and remaining. Figures carried from an earlier call, or estimated, misstate the account and can hide the low balance warning the subject requires below 20 percent, or the hard stop at zero.

**Second call sent over an in-progress call.** Ignoring the one-call-at-a-time limit produces a false status from `send.sh` that can be misread as a rejection of the task itself, or worse, the second task is assumed queued when it was refused.

**Inbound commitments beyond intent-taking.** If an inbound summary shows the agent promising a price, a time, or a callback on the human's behalf, that contradicts the make-no-commitments default unless a custom prompt from `prompt_update.sh` authorized it. Commitments invented on a call bind the human in the real world.

**Missed inbound calls from missing polling.** PollyReach does not push results; without the periodic `inbound.sh` polling the subject recommends every 5 to 10 minutes, incoming calls sit unread while the human believes the number is being watched.

## Procedure

1. For any reported outbound outcome, require the `query.sh` result with done true behind it. Match the reported result, duration, and recording or detail link to that output. No query result, no pass.
2. Lay the report beside the subject's required field list: target info, purpose, result, transcript, issue analysis if failed, credits used, remaining credits, detail link. Name any missing field as the evidence.
3. Run `balance.sh` and compare the remaining credits in the report with the live figure. Confirm the below 20 percent warning or the zero balance top-up notice appears when the balance calls for it.
4. Check the send sequence in the run log: no second `send.sh` was issued while a call was in progress, and any status false was retried only after the current call completed.
5. Confirm activation claims with `activation.sh`: the number reported to the human equals the returned `ai_virtual_phone`. Never read or quote the token in `~/.config/PollyReach/key.json` while doing this; check only that the file exists if activation is in doubt.
6. For inbound reports, read the `inbound.sh` record and compare caller info, classification, summary, and follow-up flag. Scan the transcript for commitments and check them against the active inbound prompt.
7. Confirm a polling schedule exists for inbound calls, or that the human explicitly declined one.

8. Check retry counts in the run against the subject's bounds: at most 3 retries for connection failures and at most 5 total attempts for an unreachable number, with out-of-hours calls rescheduled rather than repeated.
9. Confirm that any point where the call needed a decision beyond authorization was escalated to the human instead of decided on the call.

10. For bulk or repeated tasks, such as scheduling interviews in bulk, verify each call's record separately; a batch report that averages outcomes across calls hides the individual failures.
11. Confirm the language used on the call matches the language the human requested, since the subject offers calls in any language and a mismatch is visible in the transcript.
12. Check that the detail link in the report opens the matching call record, not a dashboard home page.

## Verdict form

`AGENT-PHONE-CALL-VERIFY: PASS` or `AGENT-PHONE-CALL-VERIFY: FAIL <mode> <evidence>` with fields: task purpose, query.sh done (yes/no), required fields present (count of 8), balance matches balance.sh (yes/no), inbound commitments within prompt (yes/no).

## Worked example

An example run: an agent reports "Reservation cancelled, all set" after calling a restaurant. The checker asks for the `query.sh` record and finds the call completed but the transcript shows the recipient saying the reservation for that date and time was not found, and the report carried no transcript, no issue analysis, and credits from an earlier call. The checker issues FAIL outcome-without-transcript, evidence: query.sh transcript contradicts the reported success and three required fields are missing. The human is told the cancellation is unconfirmed, with the transcript attached, before anyone relies on it. A follow-up call is placed only after the human sees the failed record, so the second attempt starts from what the first call actually established.

The human, seeing the transcript, chooses to call the restaurant directly to sort out which reservation exists, which is the honest outcome the original one-line report would have prevented.

## Limits

This checker verifies reports against the PollyReach records the scripts return. It cannot independently confirm what was said on a call beyond the transcript and recording PollyReach provides, cannot verify a phone number belongs to the intended business, and cannot judge whether making the call was the right course of action. It also cannot confirm that a business acted later on what it agreed during the call; a restaurant that accepted a cancellation on the phone and then lost it is outside the record this checker can read, which is why the transcript and detail link are worth keeping.

The checker reads PollyReach's records, so a call that PollyReach itself logged incorrectly would pass with wrong evidence. Where the stakes justify it, the recording linked from the detail page is the next witness to consult.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "agent-phone-call-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
