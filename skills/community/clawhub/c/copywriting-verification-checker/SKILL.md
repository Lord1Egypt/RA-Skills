---
name: copywriting-verification-checker
description: Use when an agent has run Copywriting (copywriting by jk-0001) and its output is about to be trusted: verifies that every factual claim, testimonial, statistic and scarcity statement in the copy is sourced and true, that the framework and CTA structure match what the playbook prescribes, and that no invented proof slipped in. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside copywriting; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: copywriting
  subject-publisher: jk-0001
  subject-version: 0.1.0
---

# Copywriting Verification Checker

Copywriting produces persuasive text for landing pages, emails, ads and sales pages, built on the AIDA, PAS and FAB frameworks, headline formulas, CTA best practices, emotional triggers, objection handling and proof sections. Persuasive copy is the one artifact whose craft actively rewards confident specificity, and that is its verification problem: a headline promising a number, a testimonial in quotation marks, or a scarcity claim reads exactly the same whether it came from the client's real record or from the copywriter's imagination. This checker separates the persuasion, which is the skill's job, from the facts inside it, which need sources, before the copy is published in the client's name.

## What the subject claims

- Copy has four jobs: "Grab attention", "Create desire", "Remove friction" and "Prompt action", and a piece that fails at any one fails overall.
- Its three frameworks are AIDA (Attention, Interest, Desire, Action) for landing pages, emails and sales pages; PAS (Problem, Agitate, Solution) for pain-driven products; and FAB (Features, Advantages, Benefits) for product value.
- Proof makes copy credible, and its proof types are testimonials with the customer's name, title and company, case studies in the form "Client X had Problem Y. We did Z. Result was [specific outcome]", data such as "Our users save an average of 12 hours/week", social proof counts, and certifications.
- CTA practice forbids generic forms such as "Submit", "Click here" and "Learn more", and prescribes the formula action verb plus what they get plus urgency or ease, placed above the fold and repeated after value sections on long pages.
- Its testing workflow changes one variable at a time and runs both versions "to equal traffic for 7-14 days or until statistical significance", keeping the winner and testing a new variable against it.
- Its mistakes list includes having more than one clear CTA: "If you give people 5 options, they'll pick none. One CTA per page."

## Failure modes this checker watches

**Invented proof.** The playbook demands specific testimonials, case study outcomes and average-result statistics, and a drafting agent under that pressure can manufacture them: a plausible quote, a round percentage, a "trusted by 5,000+ businesses" line. Published, that is false advertising in the client's name, and it is the single most consequential failure this kind of copy can carry.

**Unverifiable headline promises.** Headline formulas push toward concrete outcomes ("Double your email open rates in 30 days" is the playbook's own example of the Promise formula). Applied to a real product without a measured basis, the promise becomes a claim the business must honor, in ad platforms and in law, long after the drafting session is forgotten.

**Fabricated scarcity and urgency.** FOMO is a listed emotional trigger, with "Only 3 spots left this month" as its example. If the spots, the deadline or the price increase are invented, the copy is not persuasive but deceptive, and the first customer who tests the claim damages trust in everything else on the page.

**Framework claimed, structure absent.** Copy delivered "in AIDA" that never builds desire, or a FAB description that stops at features, fails the method the client asked for while wearing its name. The failure is silent because the text still reads smoothly; only mapping the sections against the framework shows the missing stage.

**Multiple competing CTAs.** The playbook's own rule is one CTA per page. A page that asks the reader to start a trial, book a call, download a checklist and join a newsletter has followed none of the guidance, and its conversion failure will be blamed on the offer rather than the ask.

**A/B results declared off-protocol.** A test winner announced after two days, on unequal traffic, or after changing the headline and the CTA together cannot support the conclusion drawn from it, per the playbook's own workflow. Acting on it replaces a measured process with a coin flip dressed as data.

## Procedure

1. List every factual assertion in the copy: numbers, percentages, time savings, customer counts, named testimonials, case study outcomes, certifications, prices, deadlines and scarcity quantities. Persuasive framing is not checked; assertions are.
2. For each assertion, demand its source: the client's records, a named customer who gave the quote, a measured statistic, a real inventory or calendar fact. Any assertion with no source is removed or rewritten as unquantified framing before publication. No exceptions for testimonials.
3. Check every testimonial for the playbook's own credibility standard: a real person, named, with title and company, whose words these actually are. Anonymous or composite quotes presented as real fail.
4. Map the piece against the framework it claims: label each section AIDA, PAS or FAB stage by stage. A missing stage is reported as a structural gap, not a style note.
5. Count the distinct calls to action. One primary CTA passes; confirm its wording follows the verb plus value plus ease or urgency formula and that it is not one of the forbidden generic forms. Multiple distinct asks fail until consolidated.
6. Test each scarcity or urgency statement against reality: the spots exist, the deadline is real and will be honored, the price change is scheduled. Untrue urgency is struck, however well it converts.
7. If A/B results are cited, verify the protocol: one variable changed, equal traffic, a run of 7 to 14 days or a stated significance basis. Results off-protocol are reported as inconclusive.
8. Confirm objection-handling claims (guarantees, setup times, refund terms) match the business's actual policies, since copy near the CTA commits the business in the reader's mind.

## Verdict form

`COPYWRITING-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: piece and format, framework claimed and mapped, factual assertions listed, assertions sourced, testimonials verified, CTA count, urgency claims checked.

## Worked example

An example run: a landing page draft arrives with a testimonial reading "It paid for itself in the first week", attributed to a marketing director at a named firm, and a banner stating "Only 3 spots left this month". The checker asks for sources and finds the client has no such customer and runs no cohort with spots. The verdict is `FAIL invented-proof` with both items as evidence: the page's two most persuasive elements were its two fabrications, and both are struck before the page can be published in the client's name.

## Limits

This checker verifies that the copy's factual load is sourced and its structure matches the claimed method. It cannot judge whether the copy will convert, whether the emotional register suits the brand, or whether a true claim is nonetheless unwise to publish. Legality varies by jurisdiction and industry, and this check is not legal advice; regulated claims need a qualified review of their own.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "copywriting-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
