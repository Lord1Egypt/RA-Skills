---
name: ai-humanizer-verification-checker
description: Use when an agent has run Humanizer (ai-humanizer by brandonwise) and its output is about to be trusted: verifies that the rewrite preserves the original meaning and facts, that claimed pattern and statistics fixes show in a rescore with src/cli.js, and that no new claims were invented. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside ai-humanizer; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: ai-humanizer
  subject-publisher: brandonwise
  subject-version: 2.1.0
---

# Humanizer Verification Checker

Humanizer rewrites AI generated text to sound natural and specific. It scans for 24 named patterns, checks
more than 500 AI vocabulary terms across 3 tiers, and computes statistical signals such as burstiness, type-
token ratio, and sentence length variation, then rewrites problem sections while claiming to preserve core
meaning and match the intended tone. Its command line runs through `node src/cli.js` with score, analyze,
report, suggest, stats, and humanize commands. A rewrite can read beautifully while quietly dropping a
qualifier, changing a number, or inventing a concrete detail, so the output needs checking against the
source, not just against taste.

## What the subject claims

- Detection covers "24 pattern detectors, 500+ AI vocabulary terms across 3 tiers", plus statistical
  analysis of burstiness, type-token ratio, and readability.
- Its statistical table puts human burstiness at 0.5 to 1.0 against AI at 0.1 to 0.3, and human type-token
  ratio at 0.5 to 0.7 against AI at 0.3 to 0.5.
- The process is: scan, compute statistics, generate suggestions, rewrite, then "Verify the result sounds
  natural when read aloud" and present it with a brief change summary.
- Core rules include preserving core meaning, using "is" and "has" freely instead of copula avoidance, one
  qualifier per claim, and naming sources or dropping the claim.
- The analyzer scores text from 0 to 100, higher meaning more AI like, via commands such as `node
  src/cli.js score` and `node src/cli.js analyze -f draft.md`.

## Failure modes this checker watches

### Meaning drift dressed as style
Rewriting a sentence to remove hedging or filler can also remove a real condition, soften a measured claim
into a stronger one, or change who did what. The text sounds more human and says something different, which
is the most consequential failure for any document that carries facts.

### Invented specificity
The subject prizes concrete specifics and opinions, and its own worked example adds sourced figures in the
rewrite. Applied carelessly, that pressure produces details, dates, or attributions that were never in the
source. Invented specificity is fabrication with good rhythm.

### Score gaming without reading improvement
Chasing the analyzer score can swap Tier 1 words for synonyms, vary sentence lengths mechanically, and strip
boldface or em dashes while leaving the writing just as generic. A lower score alone does not prove a more
natural or more accurate text.

### Tone and register mismatch
A formal, legal, or technical text flattened into casual first person voice loses the register its audience
requires. The subject says to match the intended tone, so a rewrite that imposes personality where the brief
asked for neutrality has failed its own rule.

### Residual patterns reported as removed
The change summary may claim patterns fixed while Tier 1 vocabulary, chatbot artifacts such as "I hope this
helps", sycophantic openers, or generic conclusions still stand in the final text. A summary is a claim, and
the final text is the evidence.

### Overcorrection that erases the author's voice
In pushing for personality, a rewrite can replace a writer's deliberate plain style with opinions and asides
the author never held. The text becomes more lively and less theirs, which matters when it will be published
under their name.

## Procedure

1. Keep the original and the rewrite side by side. Diff them claim by claim: every number, date, name,
   negation, and qualifier in the original must survive with the same meaning, and list any that changed.
2. Flag every concrete detail in the rewrite that has no source in the original, including new statistics,
   sources, and examples. Refuse the rewrite until each is sourced or removed.
3. Rescore the final text with `node src/cli.js score` and, where available, `node src/cli.js stats`, and
   compare against the score reported for it. A reported improvement that a rescore does not reproduce
   fails.
4. Grep the final text for a sample of Tier 1 terms the subject names, such as delve, tapestry, seamless,
   robust, and leverage, plus chatbot artifacts and filler phrases such as "in order to" and "due to the
   fact that". Count what remains against what the change summary claimed.
5. Check the 24 pattern categories most relevant to the text type, at minimum significance inflation, vague
   attributions, negative parallelisms, rule of three, and generic conclusions, by reading the final text,
   not only its score.
6. Check register: compare formality, person, and technical precision against the original and the stated
   intended tone. Flag casual insertions in formal text and sterile flatness where personality was
   requested.
7. Confirm length change is explainable by cuts the subject sanctions, such as filler removal. A large
   unexplained shortening suggests dropped content; return to step 1 for the missing passages.

8. Ask whether any opinion, reaction, or first person stance in the rewrite was present in the original.
   Opinions added by the rewrite must be flagged for the author, not passed off as their voice.
9. Read a sample of the final text aloud or line by line for rhythm claims: if the change summary claims
   varied sentence length, the final text should actually show that variation.

## Verdict form

`AI-HUMANIZER-VERIFY: PASS` or `AI-HUMANIZER-VERIFY: FAIL <mode> <evidence>` with fields: claims_preserved, invented_details, score_before, score_after_rescored, residual_patterns.

## Worked example

An example run: a draft report is humanized and the summary says hedging was removed and the score fell
sharply. This checker diffs the texts and finds "may reduce costs under pilot conditions" rewritten as "cuts
costs", dropping both the uncertainty and the condition, and a rescore shows a smaller improvement than
reported. Verdict: FAIL meaning drift dressed as style, evidence being the paired sentences and the rescored
value. The rewrite goes back rather than out.

## Limits

This checker cannot prove a text will pass any third party AI detector, and the subject's score is its own
measure, not an external standard. Naturalness is partly a reader judgement, so this checker verifies
preservation, invention, and the subject's own stated measures rather than taste. It cannot verify the truth
of facts that were already wrong in the original.

The checker keeps the paired original and rewrite, the rescore output, and the list of flagged details, so
the author can see exactly what changed.
Style preferences beyond the checks above belong to the author, and the checker should say so rather than
dress them as failures.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "ai-humanizer-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's
agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's
permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing;
standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where
the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent
Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog:
https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at
https://arcopengovernance.org/desk.
