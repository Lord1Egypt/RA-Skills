---
name: humanizer-verification-checker
description: Use when an agent has run Humanizer (humanizer by biostartechnology) and its output is about to be trusted: verifies that the rewrite preserved every fact, number, and attribution from the source text, that the named AI patterns were actually removed rather than swapped for others, and that no new claims were invented in the name of adding voice. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside humanizer; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: humanizer
  subject-publisher: biostartechnology
  subject-version: 1.0.0
---

# Humanizer Verification Checker

Humanizer rewrites text to remove signs of AI-generated writing, working from Wikipedia's "Signs of AI writing" guide: it scans for patterns such as inflated symbolism, vague attributions, negative parallelisms, and the rule of three, rewrites the flagged sections, and presents the humanized version with an optional summary of changes. A rewrite is an edit to someone's words, and an edit can quietly change what the words say. This checker compares the rewrite against the original before the rewrite replaces it.

## What the subject claims

- Its task list promises to "Preserve meaning" and to "Keep the core message intact" while it rewrites problematic sections.
- It names concrete patterns with word lists, including pattern 7's high-frequency AI vocabulary ("delve", "tapestry", "testament", "underscore", "pivotal") and pattern 5's vague attributions ("Experts argue", "Industry reports", "Some critics argue").
- Its process ends with checks that the revised text "Uses specific details over vague claims" and "Maintains appropriate tone for context".
- Its worked example replaces "Industry experts believe" with concrete content, and its changes list names each removal, for example "Removed 'serves as a testament' (inflated symbolism)".
- It also directs the editor to "Add soul" and to have opinions, varying rhythm and using first person where it fits.

## Failure modes this checker watches

### Meaning drift during cleanup
Removing a flagged phrase can take a fact with it. A sentence cut for its "-ing" analysis may have carried the only date, quantity, or condition in the paragraph. The rewrite reads better and says less, or says something slightly different, and nobody notices because the style genuinely improved.

### Invented specificity
The subject's own guidance pushes toward specific details over vague claims, and its example turns a vague founding claim into "The company was founded in 1994, according to its registration documents." If the original text and its sources do not contain that detail, the rewrite has fabricated a fact and an attribution to fix a style problem, which is the most dangerous failure this kind of edit can produce.

### Voice added where voice does not belong
The instruction to add opinions, first person, and mess is right for an essay and wrong for a contract summary, a safety notice, or a text written in someone else's name. A humanized output that inserts "I keep coming back to..." into a document the author must stand behind has changed the document's stance, not just its style.

### Pattern swapped, not removed
A rewrite can clear the listed vocabulary and still keep the underlying habit: "testament" becomes "proof", the rule of three becomes a rule of four, the negative parallelism becomes a fresh one. Checking only for the banned words passes text that still reads as machine-written and may have lost precision in the swap.

### Attribution quietly weakened or strengthened
Changing "according to a 2019 survey by the Chinese Academy of Sciences" to "researchers found", or the reverse, changes how much weight a claim carries. Style edits that touch attribution verbs and sources alter the evidence posture of the text without appearing in any summary of changes.

### Over-editing of quoted or fixed language
Quotations, titles, legal phrases, and terms of art often contain exactly the words the pattern lists flag. Humanizing inside a quotation misquotes its speaker, and humanizing a fixed term breaks references elsewhere.

## Procedure

1. Obtain the original text and the rewrite side by side. Without the original, no verification is possible; refuse to pass the rewrite on its own.
2. Extract every checkable fact from the original: names, dates, numbers, quantities, conditions, and attributions. Confirm each one appears in the rewrite with the same value and the same strength of claim.
3. List every specific detail in the rewrite that does not appear in the original. For each, demand its source in the original text or its materials. An unsourced new detail fails the run as invented specificity.
4. Scan the rewrite against the subject's own pattern lists: the AI vocabulary list, vague attribution phrases, negative parallelisms, em dash density, and boldface or list formatting. A pattern still present, in original or swapped form, is recorded.
5. Check quotations and fixed terms character by character against the original. Any change inside quotation marks fails the run.
6. Judge voice additions against the document's purpose and author. First person, opinions, or asides in a text meant to be neutral, quoted, or signed by someone else fail the run.
7. If the subject supplied a summary of changes, verify it: each claimed removal should be absent from the rewrite, and each material change in the rewrite should appear in the summary.
8. Read the rewrite aloud once, as the subject's process directs, and note any sentence whose meaning a listener would take differently from the original.

## Verdict form

`HUMANIZER-VERIFY: PASS <facts-checked> <patterns-cleared>` or `HUMANIZER-VERIFY: FAIL <mode> <quoted-passage> <evidence>`

## Worked example

An example run humanizes a company profile. The original says the firm was "established sometime in the 1990s" and cites no source. The rewrite, following the push toward specificity, reads "The company was founded in 1994, according to its registration documents." The checker lists that sentence as a new specific detail, finds no 1994 and no registration documents anywhere in the original, and fails the run for invented specificity. The style fix was real; the fact was manufactured, and the rewrite goes back for a version that keeps the honest vagueness of the source.

## Limits

This checker can verify fidelity to the original and the removal of the named patterns. It cannot judge whether the rewrite is genuinely good writing, whether a human reader would find it natural, or whether the original text was itself accurate. Humanized and faithful is not the same as true; the facts in the original still need their own sourcing.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "humanizer-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
