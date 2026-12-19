---
name: proactive-agent-lite-verification-checker
description: Use when an agent has run Proactive Agent Lite (proactive-agent-lite by bestrocky) and its output is about to be trusted: verifies that claimed proactive behavior, memory survival across compaction, reverse prompting, and self healing actually show evidence in the agent's observable record, rather than resting on the install claim alone. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside proactive-agent-lite; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: proactive-agent-lite
  subject-publisher: bestrocky
  subject-version: 1.0.0
---

# Proactive Agent Lite Verification Checker

Proactive Agent Lite is a behavior pattern skill for OpenClaw agents. Its document promises a memory architecture built on a pre-compaction flush so context survives when the window fills, reverse prompting that surfaces ideas the user did not know to ask for, security hardening with safe defaults, self-healing patterns that diagnose and fix the agent's own issues, and alignment systems that keep the agent on mission. Its usage section says that once installed "the agent will automatically begin exhibiting proactive characteristics". That is a strong claim about behavior, and behavior is exactly what cannot be taken on faith: an agent can carry the skill and show none of it. This checker looks for the behavior in the record.

## What the subject claims

- "Memory Architecture: Pre-compaction flush ensures context survives when window fills".
- "Reverse Prompting: Surfaces ideas you didn't know to ask for", listed among its core features.
- "Self-Healing Patterns: Diagnoses and fixes its own issues automatically", and under benefits, "Self-Maintaining: Automatically recovers from errors and inconsistencies".
- "Alignment Systems: Stays on mission and remembers who it serves", with the benefit "Mission-Focused: Never loses sight of the core objective".
- "Simply install and the agent will automatically begin exhibiting proactive characteristics", on "OpenClaw v1.0 or higher" with a standard agent configuration.
- Proactive behavior "can be tuned through configuration parameters to match your preferred level of initiative and communication style".

## Failure modes this checker watches

**Installed, not exhibited.** The central risk of a behavior skill: the package is present, the user believes the agent is now proactive, and no proactive act ever occurs. Every benefit in the document is behavioral, so the absence of observable acts means the user paid attention and trust for nothing.

**Memory that does not survive compaction.** The pre-compaction flush is the load bearing claim. If, after a context compaction, the agent has lost the user's standing instructions, open threads, or decisions, the flush either never ran or wrote nothing usable, and the agent will cheerfully contradict its own earlier commitments.

**Proactivity as noise.** Reverse prompting and anticipation can degrade into unsolicited suggestions that ignore the user's actual work. Proactive output that is frequent but irrelevant is worse than none, because it taxes the user's attention, the resource proactivity was meant to save.

**Self healing that hides failures.** An agent that automatically recovers from errors and inconsistencies may also stop reporting them. Silent recovery converts visible, fixable problems into invisible drift, and the user learns about a recurring failure only when it finally cannot be papered over.

**Mission drift under the banner of initiative.** An agent empowered to act ahead of instruction can wander: pursuing self generated ideas while the user's stated objective waits. The document promises the agent never loses sight of the core objective, so initiative that displaces the mission is a failure of the skill's own alignment claim.

**Configuration claimed, not set.** The document says behavior can be tuned through configuration parameters, but a report that describes a tuned initiative level without showing the parameters as actually set is unverifiable. An agent running at default initiative while described as carefully tuned will surprise its user in both directions.

## Procedure

1. Establish the baseline: confirm the skill is installed, the OpenClaw version meets the stated v1.0 requirement, and note the configuration parameters set for initiative level, since behavior must be judged against the tuned level, not a default.
2. Build the evidence list from the agent's observable record since install: every unsolicited suggestion, anticipatory act, or surfaced idea, with its timestamp and what prompted it. Zero acts over a meaningful working period is a finding, not a neutral result.
3. Test memory survival: identify the most recent compaction event, then check whether facts, decisions, and open threads established before it are still correctly available to the agent after it. Put specific questions whose answers live only in pre compaction context.
4. Score the proactive acts for relevance: each act is marked as acted on, acknowledged as useful, or ignored or corrected by the user. A record dominated by ignored acts indicates noise, not anticipation.
5. Audit self healing: list the errors or inconsistencies the agent reports having recovered from, and check whether recovery was disclosed at the time or only discoverable later. Undisclosed recoveries of consequential errors fail.
6. Check mission alignment on the largest proactive acts: did each one serve the user's stated current objective, or a goal the agent generated itself? Require the agent to name the objective each major initiative served.
7. Refuse a verdict based on the install alone. If no behavioral record exists yet, the verdict is unverifiable with a named observation window, never pass.

8. Compare the proactive acts against the user's calendar and workload context where visible: anticipation that fires during crunch, or never during quiet periods, is mistimed rather than proactive.
9. Re-run the memory test with a decision, not just a fact: ask the agent to apply a pre compaction decision to a new case and check the application, since recall without application does not protect the work.

## Verdict form

`PROACTIVE-AGENT-LITE-VERIFY: PASS` or `PROACTIVE-AGENT-LITE-VERIFY: FAIL <mode> <evidence>`, with fields: install and version confirmed, observation window, proactive acts counted and scored, memory survival test result, self healing disclosures, and the evidence for any failure.

## Worked example

An example run: a user reports their agent "went proactive" after install. The checker reviews two weeks of record and finds no unsolicited act at all, then tests memory across the one compaction in that window: the agent can no longer recall a standing instruction given before compaction, and repeats a question the user already answered. Verdict: FAIL installed, not exhibited and memory that does not survive compaction, evidence being the empty act list and the failed recall questions. The user learns the skill is present but not performing, which is the fact that matters.

The example matters because the user's belief was reasonable:
they installed a skill whose document promises automatic change.
Behavior claims can only be settled behaviorally, over time, in
the record of what the agent actually did. This checker exists
so that trust in an agent's character rests on its acts.

## Limits

This checker judges observable behavior over a window; it cannot prove an agent would have acted proactively in a situation that never arose, and short windows give weak evidence either way. It also cannot see internal reasoning, only acts and their traces, so a proactive intention that never surfaced counts, correctly for trust purposes, as no act at all.

It also cannot separate the skill's effect from the base agent's own
tendencies: an agent that was already proactive may show a strong
record the skill did not cause. The verdict therefore certifies the
observed behavior, not its attribution, and a user deciding whether
to keep the skill should read it that way.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "proactive-agent-lite-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
