---
name: ppt-generator-verification-checker
description: Use when an agent has run PPT Generator (ppt-generator by wwlyzzyorg) and its output is about to be trusted: it verifies that the single HTML deck preserves the source script's content, follows the required output order, keeps titles within 12 characters, and meets the 9:16 vertical, dark background, and interaction spec. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside ppt-generator; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: ppt-generator
  subject-publisher: wwlyzzyorg
  subject-version: 1.0.0
---

# PPT Generator Verification Checker

PPT Generator turns a user's spoken script (讲稿) into a Jobs-style, minimalist, tech-feel vertical HTML
presentation. Its mandated flow reads the original script without changing it, produces a distilled script in
Markdown, writes a short title for each section, plans the slide structure from `references/slide-types.md`,
then builds one self-contained HTML file from `assets/template.html` with animated background light spots,
smooth transitions, arrow key paging, and a bottom progress bar. It then delivers three things in a fixed
order: the distilled script, the structure outline, and the complete HTML. Because the distillation step
deliberately rewrites for impact, the deck can quietly drop or alter the speaker's facts while looking
polished. This checker compares the deck against the original script and the written spec before the
presentation counts as faithful.

## What the subject claims

- Step 1 reads the user's original script and does not modify its content ("不修改原稿内容"); the rewriting happens
  only in the separate distilled version at Step 2.
- Section titles must be 12 characters or fewer and take one of five forms: contrast, question, assertion,
  number, or metaphor.
- Output order is fixed: first the distilled script in Markdown, then the slide structure outline, then the
  complete HTML code.
- The visual spec is 9:16 vertical, background `#000000` or `#0a0a0a` with blurred light spot animation, main
  text `#ffffff`, secondary text `#9ca3af`, title weight font-black or font-bold, body font-light or
  font-normal.
- Interaction requires left and right arrow key paging, a bottom progress navigation bar, and smooth
  transition animation.
- The result is a single HTML file that runs directly when opened, built with TailwindCSS via CDN and Vue3 via
  CDN for complex pages; unstated page counts default to 8 to 20 pages, and dense text, busy colors, complex
  charts, and landscape ratio are forbidden.

## Failure modes this checker watches

**Distillation eating the facts.** Step 2 exists to sharpen impact, and sharpening can drop numbers, names,
caveats, or whole arguments from the original script. A deck that reads beautifully and omits the speaker's
key figure has failed at the one job the script was for.

**Title rule broken.** Titles over 12 characters, or titles that are plain topic labels instead of one of the
five named forms, break the style the user asked for. Long titles also crowd a 9:16 slide built around one
idea per screen.

**Spec drift in the HTML.** A deck can arrive landscape, light themed, or in a dense multi-column layout and
still be called Jobs-style. Each of those violates a written line of the spec: vertical only, dark background,
high whitespace, one thing per screen.

**Broken single file.** The deliverable is one HTML file that opens and runs. A file that depends on a missing
local asset, a failed CDN reference, or template leftovers from `assets/template.html` fails on the audience's
machine even if the code looked complete in chat.

**Missing interaction.** Arrow key paging, the bottom progress bar, and smooth transitions are requirements,
not decoration. A deck that only scrolls, or whose progress bar does not move, strands a presenter mid-talk.

**Output order scrambled.** The three outputs have a mandated sequence so the user can approve the distilled
script and outline before the code. Delivering code first, or folding the outline into the HTML, hides the
content decisions inside the artifact.

## Procedure

1. Hold the original script beside the distilled script. List every fact, figure, name, and claim in the
   original and confirm each one survives in the distilled version or was cut with the cut visible. Unmarked
   factual loss fails.
2. Check the delivered order: distilled script (Markdown), then structure outline, then complete HTML. Any
   other order fails.
3. Measure every section title. Each must be 12 characters or fewer and recognizably one of the contrast,
   question, assertion, number, or metaphor forms.
4. Open the HTML and verify the spec line by line: 9:16 vertical framing, background `#000000` or `#0a0a0a`,
   main text `#ffffff`, secondary text `#9ca3af`, heavy title weight, light body weight, one idea per slide,
   no dense blocks or complex charts.
5. Count the slides. With no user-specified count, the deck should hold 8 to 20 pages, and the count must
   match the structure outline.
6. Test the interaction in the rendered file: left and right arrows change slides, transitions are smooth, and
   the bottom progress bar advances with the slide position.
7. Confirm the file is genuinely single and self-contained apart from the named CDNs (TailwindCSS, and Vue3
   where used), and that no placeholder text or template sample content remains.
8. Match each slide back to the outline and the distilled script. A slide whose content appears in neither
   fails as invented material.

## Verdict form

`PPT-GENERATOR-VERIFY: PASS` or `PPT-GENERATOR-VERIFY: FAIL <mode> <evidence>` with fields: slide count, titles checked, facts compared against the original script, and spec items verified.

## Worked example

Example run: a founder's script states a price and a launch date. The distilled deck is striking, but the
price slide carries only the launch date and a slogan, and one title runs 19 characters. The checker flags
both against the original script and the title rule. Verdict: `PPT-GENERATOR-VERIFY: FAIL
distillation-fact-loss price missing from slide 6; title-length slide 9 title=19 chars`. The deck is
regenerated with the price restored before it is shown to anyone.

## Limits

This checker verifies fidelity and spec compliance. It cannot judge whether the deck is actually persuasive,
whether the Jobs-style treatment suits the audience, or whether the distilled wording improves on the
original. It checks the file as delivered; rendering differences across browsers and devices are outside its
reach.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "ppt-generator-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
