---
name: ui-ux-pro-max-verification-checker
description: Use when an agent has run UI/UX Pro Max (ui-ux-pro-max by xobi667) and its output is about to be trusted: verifies that the delivered UI concept, UX flow, design system tokens, or implementation plan is concrete and complete against the subject's own output standards, including states, scales, font pairings, and accessibility coverage. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside ui-ux-pro-max; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: ui-ux-pro-max
  subject-publisher: xobi667
  subject-version: 0.1.0
---

# UI/UX Pro Max Verification Checker

UI/UX Pro Max produces design intelligence for interfaces: a triage step that settles platform, stack, goal, and accessibility level, then deliverables chosen from a UI concept and layout, a UX flow, design system tokens, and an implementation plan with file level edits and acceptance criteria. It can draw on bundled data under `assets/data/` (palettes, styles, typography, ux-guidelines and stack specific CSVs) and on a token generator, `scripts/design_system.py`. Its output is advice and specification, which makes it easy to deliver something that sounds senior while missing the states, scales, and edge cases its own standards require. This checker reads the deliverable against those standards before it reaches a builder.

## What the subject claims

- Triage asks only what it must: "Target platform", "Stack", "Goal and constraints" including "accessibility level (WCAG AA?)", and what the user already has.
- Deliverables are concrete by instruction: "Always be concrete: name components, states, spacing, typography, and interactions."
- A combined request is four deliverables shipped in order: when the user says design plus UX plus code plus design system, "treat it as four deliverables and ship in that order".
- Output standards require "spacing scale, type scale, 2-3 font pair options, color tokens, component states" in the deliverable.
- Coverage is mandatory: "Always cover: empty/loading/error, keyboard navigation, focus states, contrast."
- Its bundled assets live at `skills/ui-ux-pro-max/assets/data/`, and the token script runs as `python3 skills/ui-ux-pro-max/scripts/design_system.py --help`, preferred "when the user wants a structured token output".

## Failure modes this checker watches

**Deliverable that gestures instead of specifying.** A concept described in adjectives, modern, clean, intuitive, with no named components, spacing values, or type scale, cannot be built or reviewed. The subject's first output rule is concreteness, so vagueness is not a style difference; it is a failed deliverable.

**Missing states.** Happy path screens delivered without empty, loading, and error states leave the builder inventing the hardest screens alone. Users meet those states on day one, and improvised error screens are where trust in a product quietly dies.

**Tokens that do not form a system.** Color tokens without a spacing scale, a type scale without font pair options, or component rules that omit states produce a palette, not a design system. The next screen built from it drifts, and the drift compounds across a product.

**Accessibility named, not covered.** A deliverable that says "WCAG AA" in the triage notes but never addresses keyboard navigation, focus states, or contrast has used accessibility as a label. The subject lists those three as always cover items, so their absence is measurable.

**Platform and stack mismatch.** Guidance written for web delivered for a native app, or token advice that ignores the stated stack (React, Next, Vue, Svelte, Tailwind), forces the builder to translate under pressure. The triage step exists to prevent exactly this, and a deliverable that contradicts its own triage answers fails.

**Generator output pasted without reconciliation.** Token output from `scripts/design_system.py` can conflict with the hand written concept around it, in scale steps, naming, or dark mode coverage. A deliverable that pastes generator output beside contradictory prose has two design systems, and builders will follow whichever they meet first.

## Procedure

1. Reconstruct the triage answers from the conversation (platform, stack, goal, accessibility level, starting materials) and check the deliverable against each one. Any contradiction is a finding.
2. Inventory the deliverable against the output standards list: spacing scale, type scale, 2 to 3 font pair options, color tokens, component states. Name every missing item explicitly.
3. Walk the UX flow and the screens for state coverage: empty, loading, and error for every data dependent view, plus the edge cases the flow itself implies, such as a failed payment or an expired session where relevant.
4. Check accessibility coverage in the text: keyboard navigation path described, focus states specified, and contrast addressed with values or named token pairings, not adjectives.
5. Where the deliverable cites palettes, patterns, or heuristics, ask which bundled data file under `assets/data/` supports the choice, or whether the token output came from `scripts/design_system.py`. Unsupported citations presented as sourced fail.
6. If an implementation plan is included, confirm it names exact files, a component breakdown, and acceptance criteria a reviewer could test, as the subject requires.
7. If the request combined design, UX, code, and design system, confirm all four deliverables are present and in the subject's stated order.

8. Where token output from the bundled generator is included, diff its scales and token names against the rest of the deliverable and flag every contradiction.
9. Confirm the UX flow names the critical path explicitly and marks where it can fail, rather than presenting a single uninterrupted journey from entry to success.

## Verdict form

`UI-UX-PRO-MAX-VERIFY: PASS` or `UI-UX-PRO-MAX-VERIFY: FAIL <mode> <evidence>`, with fields: triage answers used, deliverables present, standards inventory (scales, pairings, tokens, states), accessibility coverage, and the evidence for any failure.

## Worked example

An example run: an agent delivers a design system for a React dashboard, with color tokens and component rules, and reports it complete. The checker inventories it against the standards and finds no spacing scale, no type scale, one font named with no pair options, and no empty or error state for the dashboard's data widgets. Verdict: FAIL tokens that do not form a system and missing states, evidence being the inventory against the subject's own output standards list. The builder receives the gaps list instead of a half system.

The example's gaps are the ones builders feel first. A missing
spacing scale means every screen invents its own rhythm, and a
missing error state means the most stressed moment in the product
gets designed last, by whoever is on call. Checking the inventory
before handoff costs minutes; retrofitting a system costs sprints.

## Limits

This checker verifies completeness and concreteness against the subject's stated standards. It cannot judge whether the design direction is right for the product or the brand, and it cannot test the built interface, which needs its own pass once code exists. Where triage answers were never given and never asked, the checker can only flag the missing triage, not reconstruct what the answers should have been.

It also cannot validate citations to the bundled CSV data beyond
their existence and relevance; whether a palette genuinely suits a
brand is judgment, not inventory. Critique deliverables are checked
the same way as generative ones: a critique that names no components,
states, or concrete changes fails the concreteness standard it was
asked to apply to others.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "ui-ux-pro-max-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
