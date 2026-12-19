---
name: xiucheng-self-improving-agent-verification-checker
description: Use when an agent has run Self Improving Agent (xiucheng-self-improving-agent by xiucheng) and its output is about to be trusted: verifies that entries in improvement_log.md trace to real conversation events, that claimed strategy changes actually appear in later behavior, and that weekly reports match the log they summarize. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside xiucheng-self-improving-agent; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: xiucheng-self-improving-agent
  subject-publisher: xiucheng
  subject-version: 1.0.0
---

# Self Improving Agent Verification Checker

Self Improving Agent analyzes conversation quality after each session, logs improvement opportunities through `SelfImprovingAgent().log_improvement(...)`, adapts response strategies over time, and generates weekly reports with `generate_weekly_report()`. Its working files are `improvement_log.md` and the `SOUL.md` personality anchor. A self-improvement loop grades its own homework by design, so its claims of progress need an outside read before they count: a log can grow steadily while the behavior it describes never changes. This checker compares the log, the reports, and the actual later conversations against each other.

None of the three is trusted on its own. The log is evidence only where a conversation backs it, and a report is evidence only where the log backs it.

## What the subject claims

- "Quality Analysis: Evaluates conversation effectiveness" and the skill "automatically analyzes conversations after each session" when `auto_analyze` is true.
- "Learning Log: Records insights and lessons learned" in `improvement_log.md`, the configured default log file.
- "Strategy Optimization: Adapts response patterns over time."
- "Weekly Reports: Generates improvement summaries" through `generate_weekly_report()`.
- Configuration ties the system to a `soul_file`, default `./SOUL.md`, as its personality anchor.
- Manual logging runs through the Python API: `sia = SelfImprovingAgent()` followed by `sia.log_improvement("...")` with the lesson as a plain sentence.

## Failure modes this checker watches

**Phantom lessons.**
The log records an improvement that no actual conversation prompted: no failure, correction, or weak exchange stands behind the entry. The system looks reflective while learning from events that never happened.

**Logged but never applied.**
An entry says the agent will be more concise, or check a fact first, and later conversations repeat the exact behavior the entry claimed to fix. Improvement becomes a diary genre instead of a change.

**Self-graded inflation.**
Weekly reports describe rising quality while the underlying conversations show the same user corrections recurring. Because the analyzer and the analyzed are the same system, its summary drifts generous unless checked against the raw sessions.

**Anchor drift.**
Strategy changes quietly rewrite the personality anchored in `SOUL.md`, so the agent improves itself into a different agent than the one its user configured, with no single edit large enough to notice.

**Duplicate and recycled entries.**
The same lesson is logged repeatedly across weeks, padding the count of improvements while representing one insight, or none.

**Analysis without a session.**
With `auto_analyze` on, an analysis pass can be claimed for a session that was trivially short, purely mechanical, or never actually reviewed, and the weekly report then counts it as examined experience. Volume of analysis becomes a substitute for quality of attention.

## Procedure

1. Read `improvement_log.md` in full and list every entry with its date; count distinct lessons, collapsing duplicates.
2. For a sample of at least three entries, find the conversation event each one claims to learn from and confirm that event exists in the session record.
3. For each sampled entry that promises a behavior change, read a later conversation and check whether the promised behavior actually appears, and whether the old behavior recurs.
4. Recompute the weekly report's claims from the log itself: entries counted, themes named, and any quality trend asserted. Flag any report statement with no log entry behind it.
5. Diff `SOUL.md` against its prior version if one exists; list every change and check whether a logged improvement authorized it.
6. Confirm `auto_analyze` and the configured file paths match the setup the user believes is running.
7. Check the dates: entries and report periods must line up with the sessions they claim to cover, and no entry may predate the conversation it claims to learn from.
8. Refuse to pass a report whose improvement claims cannot be traced to log entries, or log entries that cannot be traced to real conversations.

## Verdict form

`XIUCHENG-SELF-IMPROVING-AGENT-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: entries checked, entries traced to real events, behavior changes confirmed in later sessions, report claims recomputed, SOUL.md changes found.

## Worked example

An example run: a weekly report states that technical explanations became more concise over the week, citing five logged improvements. The checker traces the five entries to two distinct lessons, then reads three later technical answers and finds the same long preamble the first lesson promised to drop. The verdict is FAIL logged-but-never-applied, with the lesson and the later answers named as evidence.

On a passing run, each sampled lesson names a real exchange, the promised change is visible in at least one later session, and the weekly report's numbers recompute from the log without remainder.

## Limits

This checker can verify that a lesson traces to a real event and that a stated behavior change shows up in sampled later sessions. It cannot measure conversation quality in the abstract, and it cannot prove a change was caused by the log rather than by the user asking differently. Sampling means a behavior could have changed in sessions the checker did not read.

It also cannot see improvement the system made without logging it, which cuts the other way: an agent may genuinely improve while its log stays thin. The checker grades the record of improvement, and where the record and the behavior disagree, it reports the disagreement rather than choosing a side.

Run this checker on a cadence, not only when a report looks suspicious. Self-improvement systems drift slowly, and a monthly trace of log against behavior catches what a single proud report never will.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "xiucheng-self-improving-agent-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
