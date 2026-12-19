---
name: marketing-mode-verification-checker
description: Use when an agent has run Marketing Mode (marketing-mode by thesethrose) and its output is about to be trusted: verifies that recommendations are grounded in the user's actual product, stage, and budget, that any metric, benchmark, or platform claim is sourced or labelled as a framework heuristic, and that persuasion tactics stay within the skill's own honesty limits such as genuine scarcity only. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside marketing-mode; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: marketing-mode
  subject-publisher: thesethrose
  subject-version: 1.0.0
---
# Marketing Mode Verification Checker

Marketing Mode is a knowledge base that combines 23 marketing skills covering strategy, psychology,
content, SEO, conversion optimization, and paid growth, presented through a strategist persona. Its
workflow starts with discovery questions about product, audience, stage, budget, and goals, then
recommends tactics drawn from its parts, from the 5-phase launch framework and 140 plus marketing ideas
to the SEO audit priority order, the 7 copy editing sweeps, and its A/B test setup rules. Advice is easy
to produce and hard to check, which is exactly why its output needs verification before money or
reputation is spent following it.

## What the subject claims

- It combines 23 comprehensive marketing skills, and its related skills list names them, including
   marketing-ideas, seo-audit, programmatic-seo, copywriting, copy-editing, page-cro, ab-test-setup,
   paid-ads, and referral-program.
- Launch work follows a 5-phase framework: Internal, Alpha, Beta, Early Access, and Full Launch, each
   with its own tasks such as building a waitlist and refining pricing.
- The SEO audit has a fixed priority order: crawlability and indexation first, then technical
   foundations, on-page optimization, content quality, and authority and links, with Core Web Vitals
   targets of LCP under 2.5s, INP under 200ms, and CLS under 0.1.
- Copy editing runs 7 sweeps: clarity, voice, proof, impact, emotion, format, and authenticity.
- A/B tests require a hypothesis, sample size calculation, and statistical significance at 95 percent
   confidence or better, testing one variable at a time.
- On scarcity, the document's own rule is plain: limited-time offers and low-stock warnings, "Only use
   when genuine."

## Failure modes this checker watches

**Advice without discovery.** The skill's own activation step is to ask about product, audience, stage,
budget, and goals before recommending. Output that jumps straight to tactics, with no sign those
questions were asked or answered, is generic advice wearing a framework's clothes, and it will misfit the
user's actual situation.

**Invented numbers.** Frameworks invite confident figures: conversion benchmarks, expected lift, market
sizes, channel returns. If a number in the output has no source the user can check, it is a guess
presented as a measurement, and budgets get set on it.

**Fake scarcity and pressure tactics.** The document permits scarcity only when genuine. Recommendations
to invent low-stock warnings, false deadlines, or padded social proof cross the skill's own line and
expose the user to real reputational and regulatory harm.

**Test theatre.** A proposed A/B test with no hypothesis, no sample size, or a winner declared below 95
percent confidence teaches the user to trust noise. The checker holds test plans and test readings to the
skill's stated standard.

**Framework mismatch.** Applying enterprise tactics to a pre-launch product, or a full launch push before
the Alpha and Beta phases produced testimonials and refined positioning, misuses the 5-phase framework.
Sequencing errors waste the one launch a product gets.

**SEO specifics stated without a check.** Claims about a real site, such as crawlability problems, title
tag lengths, or Core Web Vitals scores, are measurable facts about that site. Output that asserts them
without an actual audit or measurement behind it fails, however sound the checklist itself is.

## Procedure

1. Check the discovery record. Confirm the output rests on answers about product, target customer, stage,
   budget, team size, and goals. If those were never gathered, mark the recommendations as ungrounded.
2. Trace every number. For each metric, benchmark, or projected result in the output, ask for its source.
   Keep framework heuristics only when they are labelled as heuristics, and strike figures with no source
   at all.
3. Audit the persuasion tactics. List every scarcity, urgency, anchoring, and social proof element
   recommended, and verify each one corresponds to something true about the user's offer, such as a real
   deadline or a real customer count.
4. Review any test plan against the stated standard: a written hypothesis, a sample size calculation, one
   variable at a time, and a 95 percent confidence bar before a winner is called.
5. Check sequencing. Place the recommendations on the 5-phase launch framework and confirm the user's
   current phase supports them, and that earlier phase outputs the plan depends on actually exist.
6. For SEO or site claims, require the underlying check. Compare asserted facts about the user's site
   against an actual crawl, audit output, or measurement, and refuse claims that rest only on the
   checklist.
7. Confirm the recommendation set is selective. The skill's own models, from Pareto to Circle of
   Competence, argue for focus; a plan that recommends everything at once contradicts its source.

## Verdict form

`MARKETING-MODE-VERIFY: PASS` or `MARKETING-MODE-VERIFY: FAIL <mode> <evidence>`, with fields: discovery
   completed (yes or no), numbers traced to sources (count kept, count struck), persuasion tactics
   verified genuine (yes or no), test plans meeting the 95 percent standard, launch phase fit, and the
   evidence for any fail.

## Worked example

An example run: an agent recommends a launch push built on a countdown timer, a claim that a landing page
change will lift conversions by 30 percent, and an A/B test to be read after 200 visitors. The checker
finds no genuine deadline behind the timer, no source for the 30 percent figure, and a test plan far
below the sample size its own significance rule needs. Verdict: FAIL fake scarcity and invented numbers,
evidence being the timer recommendation against the skill's genuine-only rule and the unsourced lift
figure. The remaining channel advice can be reissued once those are removed.

## Limits

This checker can verify grounding, sourcing, sequencing, and honesty against the subject's own stated
rules. It cannot predict whether a sound marketing tactic will work in a given market, and it cannot
audit a live site or ad account it has no access to. Judgments about brand fit and taste stay with the
user.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "marketing-mode-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
