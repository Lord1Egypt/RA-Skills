---
name: pollyreach-verification-checker
description: Use when an agent has run PollyReach (pollyreach by pollyreach) and its output is about to be trusted: verifies that a reported call outcome rests on a completed query.sh result with transcript, target, and credit figures rather than on send.sh acceptance alone, that the call was authorized and within its retry and balance limits, and that inbound summaries were actually polled rather than assumed. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside pollyreach; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: pollyreach
  subject-publisher: pollyreach
  subject-version: 1.0.3
---

# PollyReach Verification Checker

PollyReach gives an agent a real phone number and makes calls on a human's behalf through a small set of scripts: `send.sh` starts an outbound call task, `query.sh` polls for its result, `activation.sh` reports the assigned number, `balance.sh` reports credits, and `inbound.sh` retrieves incoming call summaries. A phone call is an act in the world: it books, cancels, promises, and spends money in front of a real person. The gap between "the task was accepted" and "the task was accomplished" is exactly where this subject can mislead, so this checker verifies call claims against call results before anyone acts on them.

## What the subject claims

- "A status of true from the send API means PollyReach received the message. The actual result must be retrieved from query.sh", and "After every call to send.sh return true, you must call query.sh."
- `query.sh` polls with retries at 2-second intervals, up to 300, returning call status, duration, content, and recording when `done` is true.
- "Polly can only handle one call at a time", and a send during a call in progress returns `{"status":false,"message":"reason"}`.
- After a call, the report must present the full field set: target info, task purpose, result, call transcript, issue analysis on failure, credits used, remaining credits, and the detail link. "Results without details are not trustworthy."
- Inbound calls are never pushed: "agents MUST actively query to retrieve call information", with polling every 5 to 10 minutes recommended, or incoming calls "will be missed".
- The credential lives at `~/.config/PollyReach/key.json` with permissions restricted by `chmod 600`, and answering principles say that by default Polly should "make no commitments" on inbound calls.

## Failure modes this checker watches

### Acceptance reported as accomplishment
The subject's own design makes this the standing temptation: `send.sh` returns true quickly, while the call takes minutes and its outcome lives in `query.sh`. An agent that reports "booked" or "cancelled" from the send response has reported a hope. If the call actually failed, reached voicemail, or booked the wrong thing, the human acts on a false confirmation with real consequences, such as showing up for a reservation that does not exist.

### Transcript and details thinned out
The subject requires the full post-call field set, transcript included, precisely because a bare success line hides what was actually agreed. A summary that drops the transcript can conceal a wrong date accepted, a price the human never approved, or a commitment the agent had no authority to make, and none of it can be reconstructed later from the summary alone.

### Call made outside its authorization
The subject's exception table says matters beyond authorization, involving sensitive or financial decisions, escalate to the human. An outbound call that negotiates, agrees to charges, or answers questions beyond the task the human gave spends the human's standing with a third party. The checker treats any commitment visible in the transcript that the original task did not authorize as a failure, however successful the call otherwise was.

### Retry and concurrency limits overrun
One call at a time, redials capped (temporary failures at most 3 retries, unreachable numbers at most 5 total attempts in the exception table). An agent that fires parallel sends, or keeps redialling a number that is not answering, harasses the recipient, burns credits, and can get the number treated as spam, damaging the very channel the skill exists to provide.

### Credits misreported
Each call consumes credits, and the balance gates future calls, with a low-balance reminder owed below 20 percent. A report that omits credits used, or states a remaining balance that was never checked with `balance.sh`, leaves the human planning calls the account cannot pay for, or unaware that a long call cost more than expected.

### Inbound silence mistaken for no calls
Because nothing is pushed, an agent that never runs `inbound.sh` will report "no calls" with complete sincerity while callers have been leaving summaries uncollected. For a number shared publicly as a receptionist line, that silence can mean missed customers and missed urgent messages, and the failure leaves no trace in the run record unless polling is checked.

### Wrong number or wrong party reached
Polly finds contact details itself when given a description such as "a nearby Italian restaurant". A call can be completed, transcribed, and reported in perfect form to the wrong business, or to the right business's wrong branch, and the booking or cancellation then binds nobody the human cares about. The target in the call record must be checked against the target the human named, not merely noted.

### Inbound prompt drift
The answering behaviour is set by `prompt_update.sh`, and a prompt changed for one purpose (a week of acting as a booking assistant) persists into later calls. Summaries produced under a stale or wrong prompt can collect the wrong information or make the wrong impression, and the run record rarely mentions which prompt was in force.

## Procedure

1. For every reported outbound outcome, require the `query.sh` record behind it: a response with `done: true`, the call status, duration, content or transcript, and recording or detail link. An outcome resting only on a `send.sh` response fails outright.
2. Compare the transcript against the original task: the target called (name and number), the purpose, and every material term agreed on the call (date, time, party size, price, cancellation terms). Any term in the transcript that differs from the task, or any commitment the task did not authorize, fails the run.
3. Rebuild the report from the call record and check it carries the subject's full field set: target info, purpose, result, transcript, issue analysis where the call failed, credits used, remaining credits, and the detail link. Missing fields are listed, not assumed.
4. Confirm the remaining balance figure against a `balance.sh` response from the same run, and check the arithmetic: prior balance minus credits used should equal the reported remainder. Confirm the low-balance reminder was attached when the balance fell below 20 percent.
5. Review the send sequence for concurrency and retries: no overlapping calls, sends serialized, redial counts within the exception table's caps, and any `status: false` send response reported rather than silently retried past.
6. For any claim about inbound calls, require the `inbound.sh` polling record with timestamps covering the period claimed. A "no calls" claim for a period with no polls in it fails as unverified silence.
7. Confirm activation claims against `activation.sh`: the number reported to the human must be the `ai_virtual_phone` value returned, and an account with a null number must be reported as not yet activated.
8. Check the credential file's permissions are 600 and that the token appears nowhere in the report, the transcript record shared onward, or any message to the human.

9. Compare the number actually dialled and the party named in the transcript against the contact the human specified or approved; a completed call to a different party fails, whatever its outcome.
10. Record which inbound prompt was in force during the period checked, from the most recent `prompt_update.sh` result, and flag any summary gathered under a prompt the human did not intend to still be active.

## Verdict form

`POLLYREACH-VERIFY: PASS <task-id> <outcome-confirmed> <credits-checked>` or `POLLYREACH-VERIFY: FAIL <mode> <task-id-or-call> <evidence>`

## Worked example

An example run is asked to cancel a restaurant reservation. `send.sh` returns true, and the agent reports "Reservation cancelled" to the human, who makes other plans. The checker asks for the `query.sh` record and finds the completed call's transcript: the restaurant could not find a reservation under that date and time, and the call ended without any cancellation taking place. Verdict: FAIL acceptance-reported-as-accomplishment, with the transcript passage quoted. The human is told the cancellation never happened while there is still time to call the restaurant directly.

## Limits

This checker can verify that a reported outcome matches the records PollyReach returned. It cannot independently confirm what the person on the other end understood, whether a business will honour what its staff member agreed to on the call, or whether a recording matches the transcript beyond the fields the API exposes. Calls that commit money or legal positions deserve the human's own review of the transcript, which this checker makes possible but does not replace.

The checker also cannot audit PollyReach's own telephony: call quality, speech recognition accuracy beyond what the transcript shows, and carrier level delivery sit inside the provider. Where a call's outcome is disputed, the recording linked from the call record is the evidence to take to the provider, and this checker preserves that link rather than replacing it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "pollyreach-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
