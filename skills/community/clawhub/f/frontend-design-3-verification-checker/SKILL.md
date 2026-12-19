---
name: frontend-design-3-verification-checker
description: Use when an agent has run Frontend Design (frontend-design-3 by michaelmonetized) and its output is about to be trusted: checks that delivered frontend code follows a stated bold aesthetic direction, avoids the named anti-patterns such as Inter and purple gradients on white, and is working production grade code rather than a static mock. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside frontend-design-3; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: frontend-design-3
  subject-publisher: michaelmonetized
  subject-version: 0.1.0
---

# Frontend Design Verification Checker

Frontend Design creates frontend interfaces, web components, pages, and applications, starting from design thinking about purpose, tone, constraints, and differentiation, then implementing real working code in HTML, CSS, and JavaScript or a framework such as React or Vue. Its promise is distinctive, production grade work that avoids generic AI aesthetics. Because polished looking code can still be generic, broken, or off brief, the delivered interface needs checking against its own stated direction and anti-patterns before it counts as done.

Review the interface in use, not only in a still image. Resize it, tab through it, and follow the main path a visitor would take, because composition, motion, and spacing failures often appear between screens rather than on the hero section that gets shown.

## What the subject claims

- Design thinking before coding: purpose, tone picked from extremes such as "brutally minimal" or "maximalist chaos", constraints, and differentiation, summarised as what makes the result unforgettable.
- Typography guidance to avoid generic fonts like Arial and Inter and to pair a distinctive display font with a refined body font.
- Anti-patterns stated as never use items: overused font families including Inter, Roboto, and Arial, "cliched color schemes (purple gradients on white backgrounds)", and predictable layouts.
- Motion guidance to prioritise CSS-only solutions for HTML and the Motion library for React, focused on one well orchestrated page load with staggered reveals.
- Output requirements that code is production grade and functional, visually striking, cohesive with a clear aesthetic point of view, and meticulously refined.

## Failure modes this checker watches

### 1. Generic output wearing a bold label

The code claims a bold direction but ships a predictable centred layout, a timid evenly distributed palette, and a common font pairing. That is exactly the cookie cutter result the subject promises to avoid, and it passes unnoticed if the checker only confirms the page renders.

### 2. Named anti-pattern shipped anyway

Inter, Roboto, Arial, or system fonts in the CSS, or a purple gradient on a white background, directly contradict the never use list. These are mechanically checkable, so missing them is a checker failure as much as a design failure.

### 3. Direction never stated or never matched

No recorded purpose, tone, or differentiation means there is nothing to verify the result against, and a maximalist brief delivered as restraint, or the reverse, shows the stated direction was decoration. Complexity must match the vision the document describes.

### 4. Looks finished, does not work

Buttons, forms, navigation, or animations that are present visually but dead in code fail the production grade and functional requirement. A screenshot cannot prove function, and broken interactions are often hidden by a strong first screen.

### 5. Same design again

The document says no design should be the same and warns against converging on common choices such as Space Grotesk across generations. A delivery that repeats the previous project's fonts, theme, and layout shows template reuse presented as fresh creative work.

## Procedure

1. Ask for the stated design direction first: purpose, tone, constraints, and differentiation, and refuse to pass work that never recorded one.
2. Read the delivered code and list the actual fonts, colours, and layout devices used; compare each against the never use anti-pattern list and against the stated tone.
3. Check that CSS variables carry the theme consistently, as the document requires, rather than scattered one off colour values.
4. Exercise every interactive element in the delivered code path, including forms, buttons, and navigation, and note any control with no working behaviour.
5. Compare the delivery against the last delivery from the same workflow for repeated font, theme, and layout choices, and name any convergence.
6. Confirm the code is complete and runnable as delivered, with no placeholder sections, lorem text presented as content, or missing assets.
7. Refuse a PASS based only on a screenshot or a self description of the aesthetic; the evidence must come from the code and from using the interface.

## Verdict form

`FRONTEND-DESIGN-VERIFY: PASS` or `FRONTEND-DESIGN-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: a landing page is delivered under a brutalist direction. The checker reads the CSS and finds Inter as the body font and a purple gradient hero on white, both on the subject never use list, and finds the main call to action button has no handler. It files FAIL mode 2 with the font declaration as evidence, and the page is reworked before it is shown as finished.

## Limits

This checker can verify fonts, colours, stated direction, completeness, and whether controls work, but taste is not fully checkable and it cannot prove an interface is memorable to its audience. It does not run user research, and accessibility or performance need their own dedicated checks beyond what is noted here.


It also cannot settle whether the chosen direction was the right commercial or cultural choice for the audience. That judgement belongs to the people commissioning and using the interface, while this checker keeps the delivery honest to the direction that was chosen.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "frontend-design-3-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
