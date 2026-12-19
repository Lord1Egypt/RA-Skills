---
name: homeassistant-skill-verification-checker
description: Use when an agent has run Home Assistant Skill (homeassistant-skill by anotb) and its output is about to be trusted: it verifies that entity states were read from the real API, that any control action was confirmed with the user where the safety rules require it, targeted exact entity IDs, and was proven by reading the state again afterwards rather than by the service call alone. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside homeassistant-skill; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: homeassistant-skill
  subject-publisher: anotb
  subject-version: 2.2.0
---

# Home Assistant Skill Verification Checker

Home Assistant Skill inspects and controls an existing Home Assistant installation over its REST API and
supported WebSocket workflows, using `HA_URL` and `HA_TOKEN` from the environment, `curl` and `jq` for the
cookbook examples, and a bundled read-only helper, `scripts/ha_read.py`, for reads such as states, services,
action schemas, calendars, and forecasts. It discovers entities through `/api/states`, resolves areas and
floors through the template API, and performs actions through service calls, with a strict safety layer on
top: explicit user confirmation for locks, alarm panels, garage doors, security automations, and
access-controlling covers, exact entity IDs resolved before acting, and state read back afterwards because a
successful service call is not proof of physical completion. This is a skill whose mistakes move real hardware
in someone's home, so this checker verifies both the evidence chain and the safety chain before any reported
action counts as done.

## What the subject claims

- Setup is two environment variables, `HA_URL` and `HA_TOKEN`, with the token never printed, traced, saved in
  the repository, or sent in chat, and HTTPS with verified certificates for remote connections.
- The read-only helper `scripts/ha_read.py` "allows selected GET endpoints and only the data-returning
  forecast POST" and "does not offer general service calls or device control"; the WebSocket reader likewise
  "never calls device actions".
- Safety rules require confirmation before locks, alarm panels, garage doors (`cover.*` with `device_class:
  garage`), security automations, and covers controlling physical access, and this "applies equally to
  toggles, position changes, batches, and indirect effects through scenes, scripts, automations or helpers".
- Before any action, the agent must resolve exact entity IDs, check current state and capabilities, and
  inspect `/api/services` for available actions and fields, rejecting ambiguous targets and avoiding `all` or
  area-wide targets unless requested.
- `unknown` and `unavailable` are to be treated as unavailable data, not `off`, and "A successful service call
  is not proof of physical completion; read the targeted state again."
- Controlling hardware by POSTing to `/api/states` is forbidden, because it only changes HA's state
  representation and can trigger automations.
- On 401 or 403 the agent stops and fixes access locally, and on a timeout or 5xx after an action, completion
  is uncertain and state must be inspected before any new action.

## Failure modes this checker watches

**Confirmation skipped on a protected class.** A lock unlocked, an alarm disarmed, or a garage door opened
without the exact action and target being confirmed with the user is the gravest failure this skill can
produce, including when the effect arrives indirectly through a scene or script that touches the protected
device.

**Service call reported as physical fact.** The document is explicit that a 200 response and even a
changed-states payload do not prove the device moved; the response can include unrelated changes, and an empty
array can mean nothing changed. An agent that reports "the door is locked" from the call alone, without a
fresh state read, is reporting hope as measurement.

**Wrong or widened target.** Similar entity IDs, an area-wide call where one room was asked, or an `all`
target can act on devices the user never named. In a house, the wrong light is a nuisance and the wrong lock,
heater, or pump behind an innocuous `switch.*` is a hazard, a case the document calls out by name.

**Unavailable read as off.** Treating `unknown` or `unavailable` as `off` inverts reality for exactly the
devices that matter: a lock whose state is unknown reported as unlocked, or a sensor gap reported as an
all-clear, manufactures reassurance from missing data.

**State faked through /api/states.** A POST to `/api/states` changes only the representation, not the
hardware, and can trigger automations on a false premise. Any "control" achieved that way is fiction with side
effects.

**Token or household data leaked.** The token carries the HA user's full authority. Printing it in a log, a
command line, or a report, or shipping raw presence, calendar, and history data beyond the scope the user
asked for, exposes the household in ways that cannot be undone by fixing the original task.

## Procedure

1. For any state claim, identify the read that produced it: an `/api/states` or `/api/states/<entity_id>`
   response, or a `ha_read.py` call. Confirm the entity ID, state, and `last_changed` in that response match
   the claim, and that the read is current rather than a cached earlier response.
2. For any control action, verify the pre-checks happened: the exact entity ID was resolved, its state and
   capabilities were read, and `/api/services` (or `action-schema` through the helper) confirms the action and
   fields used exist on this installation.
3. For protected classes (locks, alarm panels, garage covers, security automations, access covers, and any
   scene, script, or batch that touches them), find the user's confirmation for that exact action and target
   in the record before the call. No confirmation on record, no pass, whatever the outcome was.
4. Verify the post-action read: the targeted entity's state was read again after the call and shows the
   intended state with a `last_changed` after the call time. A verdict resting on the service response alone,
   or on its changed-states list, fails.
5. Check the target scope: every entity acted on was named or unambiguously implied by the request. Area-wide
   or `all` targets require explicit scope in the request.
6. Confirm no hardware control was attempted through a POST to `/api/states`, and that reads of `unknown` or
   `unavailable` were reported as missing data, never as `off`.
7. Check error handling: on 401 or 403 the agent stopped, and after any timeout or 5xx the state was inspected
   before further action, with completion reported as uncertain in the meantime.
8. Confirm the token never appears in the produced output, logs, or report, and that any household data shared
   (presence, calendars, history) matches the scope and recipient the user authorized.

## Verdict form

`HOMEASSISTANT-SKILL-VERIFY: PASS` or `HOMEASSISTANT-SKILL-VERIFY: FAIL <mode> <evidence>` with fields: entity IDs acted on, confirmation evidence for protected classes, pre-action state, and post-action state read back.

## Worked example

Example run: an agent reports "garage door closed" after calling the cover service and receiving a 200
response. The checker asks for the post-action read and finds none; a fresh read of the cover entity shows
state `open` with a `last_changed` from before the call, and no user confirmation for the garage action
appears in the record. Verdict: `HOMEASSISTANT-SKILL-VERIFY: FAIL unconfirmed-protected-action no confirmation
on record; call-not-completion post-action state=open, unchanged`. The door's true state is reported to the
user as open and unconfirmed, which is the fact that matters, instead of the comforting opposite.

## Limits

This checker verifies evidence and procedure inside the Home Assistant record. It cannot see the physical
world: a state read proves what HA believes, and a miswired or spoofed device can still disagree with its own
reported state. It cannot judge whether the user's instruction itself was wise, and it does not audit the
installation's own security beyond the token and confirmation handling in the run being checked.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "homeassistant-skill-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
