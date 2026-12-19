---
name: proactive-agent-verification-checker
description: Use when an agent has run Proactive Agent (proactive-agent by halthelobster) and its output is about to be trusted: it verifies that the WAL Protocol actually wrote corrections and decisions to SESSION-STATE.md before the reply, that the working buffer captured exchanges past the 60 percent context threshold, and that claimed completions were verified by behaviour rather than by intent or config text. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside proactive-agent; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: proactive-agent
  subject-publisher: halthelobster
  subject-version: 3.1.0
---

# Proactive Agent Verification Checker

Proactive Agent turns a task-following agent into a proactive partner through three pillars: anticipation, persistence, and self-improvement. Its machinery is concrete: the WAL Protocol writes corrections, decisions, proper nouns, and specific values to SESSION-STATE.md before responding, the Working Buffer logs every exchange in memory/working-buffer.md once context passes 60 percent, compaction recovery reads the buffer and SESSION-STATE.md first, and crons are split between prompted systemEvent jobs and autonomous isolated agentTurn jobs. The skill's own sharpest rule is to verify implementation, not intent, and this checker applies that rule to the skill itself.

Apply the check at the seams the subject itself worries about: the end of a long session, the moment after compaction, and the moment a completion is about to be reported. Those are the points where captured state either proves it survived or quietly turns out never to have existed.

## What the subject claims

- The WAL Protocol: on any correction, proper noun, preference, decision, draft change, or specific value, the agent stops, writes the detail to SESSION-STATE.md, and only then responds, because chat history is a buffer, not storage.
- The Working Buffer Protocol starts at 60 percent context, clears the old buffer, then appends both the human message and a response summary for every exchange, and after compaction the buffer is read first.
- Compaction Recovery runs in a fixed order: working-buffer.md first, SESSION-STATE.md second, then today's and yesterday's daily notes, then search, and never asks the human what was being discussed.
- Autonomous work belongs in isolated agentTurn crons, while systemEvent only prompts the main session; a check that must happen without main session attention is misbuilt as a systemEvent.
- Verify Before Reporting: code existing is not a feature working, so completion is reported only after end-to-end testing from the user's perspective, and self-improvement changes must clear the VFM scoring threshold of 50 and respect the ADL ban on unverifiable changes.

## Failure modes this checker watches

### 1. WAL write claimed but SESSION-STATE.md unchanged

The protocol's whole value is the write happening before the reply. If a correction appears in the conversation but not in SESSION-STATE.md, the detail dies at compaction while everyone believes it was captured, which is worse than never having the protocol.

### 2. Working buffer gaps in the danger zone

Past 60 percent context, every exchange must be logged. A buffer missing exchanges from that window means compaction recovery will reconstruct a partial conversation and present it as the whole, dropping exactly the late decisions most likely to matter.

### 3. Recovery that asks instead of reading

Asking the human where things left off, when working-buffer.md and SESSION-STATE.md hold the answer, breaks the recovery protocol and puts the cost of the agent's context loss back on the human. It also signals the buffer was never written.

### 4. Prompted cron reported as autonomous work

A systemEvent job that prompts the main session does not do the work when the main session is busy. Reporting such a job as an autonomous check repeats the exact failure the subject documents, where the prompt sat unread and the check never happened.

### 5. Completion reported on intent, not behaviour

Updating config text and reporting done, while the mechanism underneath is unchanged, is the subject's named failure mode. Any completion claim from this skill deserves the same test: observe the behaviour, not the description of it.

### 6. Proactive action crossing the external approval line

The guardrail is to build proactively but send nothing external without approval. A proactive surprise that sends an email, posts publicly, or pushes live has converted initiative into an unauthorised outward act.

## Procedure

1. Take the corrections, decisions, names, and specific values from the recent conversation and search SESSION-STATE.md for each one. Any item missing is a WAL failure, with the missing item named.
2. Check timestamps or ordering evidence where available: the SESSION-STATE.md write should precede or accompany the reply that used the detail, not follow a later reminder.
3. If context passed 60 percent, open memory/working-buffer.md and compare its entries against the exchanges in that window. Count and name any gap.
4. After any compaction, confirm recovery read the buffer and SESSION-STATE.md before answering, and that the recovery summary matches what those files actually contain.
5. List the crons the skill created or changed and classify each as systemEvent or isolated agentTurn. Any job whose purpose is autonomous work but whose kind is systemEvent is a failure.
6. For each completion claim, demand the behavioural test: what was run, from whose perspective, and what was observed. A config diff alone does not pass.
7. For self-improvement changes, look for the VFM scoring and check it clears the stated threshold of 50, and confirm the change is one whose effect can be verified.
8. Confirm proactive outputs stayed internal: drafts drafted, tools built, but nothing sent, posted, or pushed without an approval in the record.

## Verdict form

`PROACTIVE-AGENT-VERIFY: PASS` or `PROACTIVE-AGENT-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: after a long session compacts, the agent resumes and says the theme decision was never recorded. The checker opens SESSION-STATE.md and finds no theme entry, then checks memory/working-buffer.md and finds the exchange where the human chose blue over red was never logged either, despite context being past 60 percent. It fails under mode 1 and mode 2, and the decision is re-captured from the human before work continues.

## Limits

This checker verifies the files and job configurations the protocols depend on. It cannot measure whether a proactive suggestion was genuinely delightful, only whether the capture, recovery, and verification machinery did what the subject promises, and it cannot inspect sessions whose files have already been discarded.

It also cannot audit exchanges from before the working buffer existed, or recover a detail that was neither written to SESSION-STATE.md nor logged in the buffer. In those cases the honest verdict is that the detail is lost, and the recovery is to ask the human once and then write the answer down properly.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "proactive-agent-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
