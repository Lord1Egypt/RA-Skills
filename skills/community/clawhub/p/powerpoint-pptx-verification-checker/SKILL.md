---
name: powerpoint-pptx-verification-checker
description: Use when an agent has run Powerpoint / PPTX (powerpoint-pptx by ivangdavila) and its output is about to be trusted: verifies that an edited or created deck was inventoried before editing, that content landed in the intended placeholders, that no template placeholder text or sample charts survive, and that both content QA and visual QA were actually run on the rendered deck. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside powerpoint-pptx; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: powerpoint-pptx
  subject-publisher: ivangdavila
  subject-version: 1.0.1
---

# Powerpoint / PPTX Verification Checker

Powerpoint / PPTX creates, inspects, and edits `.pptx` decks, treating the file as OOXML with separate parts for slides, layouts, masters, media, notes, and comments. Its method is explicit: inventory the deck before replacing content, match content to the actual placeholders, preserve the deck's theme and visual language, and run content QA and visual QA as separate passes. A deck can pass a text read and still fail on screen through overflow, clipping, or a master overriding a local edit, so the finished file needs an independent pass against the subject's own rules before it is delivered.

## What the subject claims

- "For template-driven work, inventory the deck before replacing content."
- "Placeholder indexes and layout indexes are not portable assumptions."
- "Run both content QA and visual QA; missing text and broken layout are different failure classes."
- "Search for leftover template junk, sample labels, and placeholder text before calling the deck finished."
- "Assume the first render is wrong and do at least one fix-and-verify cycle before calling the deck finished."
- "Category counts and data series lengths must match or charts will break in ugly ways."
- Speaker notes, comments, and linked assets "can live outside the visible slide surface" and can stay broken when the slide looks fine.

## Failure modes this checker watches

### Leftover placeholder and sample content
Template text such as sample labels, lorem-style filler, or the template's own sample chart survives into the delivered deck because nobody searched for it. The audience reads the template's words as the presenter's.

### Content in the wrong placeholder
A title lands in a body box or text goes to the wrong layer because the editor assumed a placeholder index from another deck. Extraction still finds the words, so a text-only check passes a deck that reads wrong on screen.

### Overflow and clipping never rendered
Text overflows its box, shapes clip at slide edges, or contrast fails, and none of it is visible in code or text extraction. Without a render pass the deck is declared finished while visibly broken.

### Chart data mismatch
The chart's category count and series lengths disagree with the labels or the source numbers, so the chart renders a plausible shape that misstates the data it claims to show.

### Broken notes, comments, and linked media
Speaker notes carry last quarter's talking points, comments point at deleted content, or a linked image is missing, while the visible slides look clean. The failure surfaces only when the deck is presented or shared.

### Theme and aspect drift
Slides combined from multiple sources keep different masters, fonts substitute and shift line breaks, or a 16:9 deck inherits 4:3 placements. Each slide looks locally reasonable and the deck as a whole looks stitched together.

## Procedure

1. Open the delivered `.pptx` and inventory it independently: slide count, layouts used, placeholders per slide, notes, comments, and media parts. Compare against the inventory the run claims to have taken.
2. Extract all slide text and search it for template leftovers: placeholder prompts, sample labels, filler text, and the template's original example wording.
3. For each slide, confirm each content piece sits in the placeholder type the layout intends (title in title, body in body, chart in chart placeholder) by inspecting the OOXML parts, not by text order alone.
4. Render every slide to an image (or a thumbnail grid) and inspect for overflow, clipped shapes, overlap, weak contrast, and empty placeholders.
5. For each chart, extract its embedded data and compare category counts, series lengths, and values against the source figures the deck claims to present.
6. Read all speaker notes and comments and confirm they belong to this deck's content, with no stale or template text.
7. Check that all media parts referenced by slides exist in the package and that image links resolve.
8. Confirm a single theme and aspect ratio across slides, and note any font the deck requires that is not a common portable font.
9. Confirm at least one fix-and-verify cycle happened after the first render; a deck delivered from its first render unverified fails this step.

10. Compare the slide titles in order against the intended outline, so a duplicated or dropped slide shows up as a sequence break rather than passing unnoticed.
11. Open the deck in a second renderer where one is available and note any slide whose layout shifts materially between renderers.

## Verdict form

`POWERPOINT-PPTX-VERIFY: PASS` or `POWERPOINT-PPTX-VERIFY: FAIL <mode> <evidence>`, with fields: file checked, slides rendered, placeholders inspected, charts rechecked, notes and comments read.

## Worked example

An example run: an agent rebuilds a quarterly deck from a company template and reports it finished after a text extraction check. The checker renders the thumbnail grid and finds slide 6 still shows the template's sample bar chart, and its text search finds "Click to add title" surviving on slide 9's notes page. Verdict: FAIL leftover-placeholder-content, evidence naming slides 6 and 9 and the surviving strings.

## Limits

This checker verifies the deck file as delivered; it cannot judge whether the deck's argument is persuasive or its numbers wise, only whether charts match their stated sources. Rendering can differ slightly between PowerPoint, LibreOffice, and conversion pipelines, so a pass here does not guarantee identical rendering everywhere. Animations and transitions are outside this procedure.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "powerpoint-pptx-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
