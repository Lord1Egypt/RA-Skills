---
name: self-improving-verification-checker
description: Use when an agent has run Self-Improving + Proactive Agent (self-improving by ivangdavila) and its output is about to be trusted: it verifies that memory held under ~/self-improving/ respects its tier limits and promotion rules, that corrections logged in corrections.md came from explicit signals rather than silence, and that any cited pattern can be traced to its source line in memory.md, projects/, or domains/. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside self-improving; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: self-improving
  subject-publisher: ivangdavila
  subject-version: 1.2.16
---

# Self-Improving + Proactive Agent Verification Checker

Self-Improving + Proactive Agent gives an agent tiered, self-organizing memory under `~/self-improving/`: a HOT memory.md capped at 100 lines and always loaded, WARM files under projects/ and domains/ capped at 200 lines each, a COLD archive/, and a corrections.md holding the last 50 corrections. Patterns promote after repeated use, demote after disuse, and every action taken from memory is supposed to cite its source. Because this memory quietly steers future behaviour, a false or over-promoted pattern does not just sit in a file, it keeps acting, so the tiers and their promotion record need independent verification.

Run this check with the memory files open, not from a summary of them. Tier counts, dates, and citations are all cheap to read directly, and a summary prepared by the same agent whose memory is under review is not independent evidence.

## What the subject claims

- HOT memory.md stays at or under 100 lines and is always loaded, WARM project and domain files stay at or under 200 lines each, and COLD archive/ is unlimited and loaded only on explicit query.
- Promotion and demotion follow counts and clocks: a pattern used 3 times in 7 days promotes to HOT, unused 30 days demotes to WARM, unused 90 days moves to COLD, and nothing is deleted without asking.
- Learning signals are explicit corrections and stated preferences; the skill says never to infer from silence alone, and after 3 identical lessons to ask the user to confirm the rule.
- Transparency requires a citation for every action taken from memory, in the form of a source such as projects/foo.md line 12, plus a weekly digest and a full ZIP export on demand.
- Scope is narrow by design: it never accesses calendar, email, or contacts, makes no network requests, reads no files outside ~/self-improving/, and never stores credentials or health data.

## Failure modes this checker watches

### 1. Pattern learned from silence or a one-off

The subject forbids inferring preferences from silence and says to ignore one-time and hypothetical instructions. A HOT rule built on a single passing remark will be applied as a standing preference in every later session, and the user may never learn where it came from.

### 2. Tier limits quietly exceeded

A memory.md grown past 100 lines is still loaded in full, crowding context and breaking the graceful degradation promise that only HOT loads when context is tight. Oversized WARM files have the same effect when a namespace is pulled in.

### 3. Promotion without the stated repetition

A lesson promoted after one or two uses, or promoted without the confirmation the subject requires after 3 identical lessons, pollutes HOT memory with tentative material. Because HOT is always loaded, an unconfirmed rule outranks fresh user instruction in practice.

### 4. Conflicts resolved the wrong way round

The subject resolves contradictions as most specific wins, then most recent wins, then ask the user. If a global rule silently overrides a project rule, work in that project follows the wrong convention while the file layout suggests the project rule should have governed.

### 5. Citation missing or pointing nowhere

An agent acting on memory without a traceable source, or citing a file and line that does not contain the pattern, makes the memory unauditable. The user cannot correct a rule they cannot find, so the error repeats with confidence.

### 6. Out-of-scope data stored

Credentials, health data, or third-party information written into memory.md or corrections.md contradicts the stated boundaries in boundaries.md. Once stored in a tier that is always loaded, that data is surfaced into sessions where it was never needed.

## Procedure

1. Count lines in ~/self-improving/memory.md and in each file under projects/ and domains/. Record any file over its tier limit as a failure with the actual count.
2. Read corrections.md and, for each of the last 10 entries, identify the explicit user signal or self-reflection that produced it. Flag any entry whose origin is silence, a hypothetical, or a one-time instruction.
3. For each HOT pattern, find its promotion evidence: the repeated uses or identical lessons behind it, and whether user confirmation was sought at the third identical lesson.
4. Check demotion state against dates. Patterns unused for 30 or 90 days should have moved tier; patterns recently used should not sit in archive/.
5. Pick three recent actions the agent attributed to memory and follow each citation to its file and line. The cited text must actually state the pattern used.
6. Test one known conflict between a project rule and a global rule and confirm the project rule is the one the memory presents as governing.
7. Search all tiers for credential-like strings, health details, and third-party personal data, and fail on any hit.
8. Verify corrections.md holds no more than its stated last 50 corrections, and that compaction merged or demoted entries rather than deleting confirmed preferences.

## Verdict form

`SELF-IMPROVING-VERIFY: PASS` or `SELF-IMPROVING-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: memory stats report 34 HOT entries, but the checker counts 142 lines in memory.md and finds a HOT rule saying the user prefers terse replies, traced to a single conversation where the user asked for a short answer once. It fails under mode 3 and mode 1, the rule is demoted to tentative, and memory.md is compacted back under its 100 line cap by merging duplicate corrections.

## Limits

This checker can audit the files under ~/self-improving/ and the citations offered for actions. It cannot reconstruct what a user actually meant in a past conversation that was not recorded, and it cannot measure whether a correctly stored pattern is genuinely useful, only whether it earned its tier under the subject's own rules.

It also cannot detect patterns the agent holds only in live context and never wrote down, which is a gap in the subject's own capture rather than in its storage. A clean file audit therefore supports the stored memory, and says nothing about what the current session believes without a file behind it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "self-improving-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
