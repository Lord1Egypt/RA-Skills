---
name: moltguard-verification-checker
description: Use when an agent has run MoltGuard - Security & Antivirus & Guardrails (moltguard by thomaslwang) and its output is about to be trusted: verifies that the plugin is actually installed and active with quota remaining, that any claimed detection is evidenced by a real detection record rather than a staged demonstration, and that credentials and plan state match what the run reports. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside moltguard; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: moltguard
  subject-publisher: thomaslwang
  subject-version: 6.8.16
---
# MoltGuard - Security & Antivirus & Guardrails Verification Checker

MoltGuard is an OpenClaw security plugin by OpenGuardrails that is meant to protect an agent and its user
from prompt injection, data exfiltration, and malicious commands hidden in files and web content, with
detection performed by a service the document calls Core. Installation is a single command, `openclaw
plugins install @openguardrails/moltguard`, status and account state are read through slash commands such
as `/og_status`, `/og_claim`, and `/og_dashboard`, and credentials are saved under
`~/.openclaw/credentials/moltguard/`. A security tool's own claims deserve the most sceptical checking of
all, because a guard that is absent, exhausted, or pointing at the wrong Core still lets a user believe
they are protected. This checker verifies the guard's state from evidence, not from its announcements.

## What the subject claims

- Installation is `openclaw plugins install @openguardrails/moltguard`, after which the document says
   protection works immediately, with 500 free security detections per day on the free plan.
- `/og_status` shows the API key, quota usage, plan, and protection mode, and `/og_claim` shows the Agent
   ID and API Key used to link the agent to an account on Core so agents share one account quota.
- Detection is performed by Core across three risk surfaces: prompt and instruction risk, behavioural
   risk such as dangerous commands and file deletion, and data risk such as secret leakage and PII
   exposure.
- The document names a specific technology, Intent-Action Mismatch Detection, described as catching
   agents that say one thing but do another.
- Onboarding saves credentials to `~/.openclaw/credentials/moltguard/`, and enterprise enrolment can
   redirect the plugin to a private Core by running the `enterprise-enroll.mjs` script, reversed by
   `enterprise-unenroll.mjs`.
- Plans are tiered by quota, from the free 500 per day through Starter at 100K per month, Pro at 300K per
   month, and Business at 2M per month, and updates run through `openclaw plugins update moltguard`
   followed by a gateway restart.

## Failure modes this checker watches

**Protection claimed, plugin absent or inactive.** A run can report the guard active when the install
failed, the gateway was never restarted after an update, or the plugin is disabled. The user then handles
hostile content with a confidence nothing is backing. Only a live status read settles it.

**Demonstration mistaken for detection.** The subject's own test ritual reads a sample file containing a
hidden injection and reports a detection. A staged sample proves at most that one known file triggered
something once; it says nothing about coverage of the user's real files, mail, or web content.
Verification must not let a demonstration stand in for operating evidence.

**Quota silently exhausted.** The free tier allows 500 detections per day, and shared claiming pools
quota across agents. A guard that has hit its limit may stop detecting while still appearing installed. A
status claim from the morning does not cover an evening run.

**Wrong Core, wrong account.** Enterprise enrolment redirects detection to a private Core, and claiming
links agents to a shared account. A run pointed at an unintended Core, or claimed under the wrong
account, sends the user's content metadata to a different service than the one they think is judging it.

**Credential exposure in the checking itself.** The claim flow displays the Agent ID and API Key for
pasting into a portal. A run that left the full API key in a transcript, a report, or a shared file has
leaked the guard's own credential, and `/og_status` output needs the same care.

**Coverage overstatement.** The document lists broad protection categories, but detection is performed
remotely by Core and its real sensitivity is not observable from the skill text. Any claim that a
specific real attack was or would be caught needs a detection record for that item, not the category
list.

## Procedure

1. Confirm installation from the system, not the report. Check that the plugin appears in the OpenClaw
   plugin state and that the gateway has been restarted since the last install or update.
2. Read live status. Run `/og_status` and record the plan, protection mode, and quota used and remaining
   at the time of the run being verified. Refuse a protection claim for any period after the quota shown
   is exhausted.
3. Separate demonstration from operation. If the run's evidence is the sample file exercise, classify it
   as a demonstration only, and require at least one detection record tied to a real item from the user's
   own work before accepting any coverage claim.
4. For each claimed detection, find its record: the item examined, the risk surface it was filed under
   (prompt, behavioural, or data), and the outcome. A detection with no item and no record is an
   anecdote, not a finding.
5. Verify the Core target. Establish whether the plugin is pointed at the public Core or an enterprise
   Core, and confirm that matches the user's intention, checking whether the enrol or unenrol scripts
   were run during the period in question.
6. Verify account linkage. If claiming was used, confirm the agent is linked to the account the user owns
   and that pooled quota across claimed agents is understood, rather than assumed per-agent.
7. Scan the run's outputs for the API key. Confirm no full key appears in transcripts, reports, or files,
   and that credentials remain only under `~/.openclaw/credentials/moltguard/`.

## Verdict form

`MOLTGUARD-VERIFY: PASS` or `MOLTGUARD-VERIFY: FAIL <mode> <evidence>`, with fields: plugin installed and
   active (yes or no), status read at verification time (plan, protection mode, quota remaining), Core
   target confirmed (public or enterprise, as intended), detections evidenced by records (count, split by
   demonstration versus real items), API key exposure found, and the evidence for any fail.

## Worked example

An example run: an agent reports that the guard is active and caught an injection, offering the sample
file exercise as proof, late in a heavy day. The checker reads `/og_status` and finds the plan is the
free tier with the day's 500 detections already used, shared across two claimed agents. The claimed catch
has no record beyond the staged sample. Verdict: FAIL quota exhausted and demonstration mistaken for
detection, evidence being the status output and the absence of a detection record for any real item.
Protection claims pause until quota resets or the plan changes, and the report is corrected to say what
was actually shown.

## Limits

This checker verifies installation, status, quota, targeting, and records. It cannot measure the remote
Core service's true detection quality, false negative rate, or handling of the content sent to it,
because that service is a black box from the skill document. It also cannot retroactively protect content
that was handled while the guard was inactive or exhausted.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "moltguard-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
