---
name: superdesign-verification-checker
description: Use when an agent has run SuperDesign (superdesign by mpociot) and its output is about to be trusted: verifies that generated frontend code follows the subject's own workflow and rules, including its layout and theme steps, oklch semantic color variables, contrast and touch target minimums, and no invented image URLs. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside superdesign; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: superdesign
  subject-publisher: mpociot
  subject-version: 1.0.0
---

# SuperDesign Verification Checker

SuperDesign guides frontend work through a four step workflow: layout design with ASCII wireframes, theme design for colors, fonts, spacing, and shadows, animation design for micro-interactions, and only then implementation. Its theme system is specific: semantic variables such as `--primary`, `--secondary`, and `--muted`, colors defined in oklch, light and dark mode considered from the start, and named patterns including a Vercel and Linear style dark mode, neo-brutalism, and glassmorphism. Generated UI always looks plausible in a screenshot. Whether it obeys the rules it was supposedly built under, and whether it works for a keyboard user or a small screen, is what this checker settles.

## What the subject claims

- The workflow order is fixed: "Layout Design", "Theme Design", "Animation Design", then "Implementation", with the layout sketched in ASCII before coding.
- Color rules: "NEVER use generic bootstrap-style blue (#007bff)", "Prefer oklch() for modern color definitions", and "Use semantic color variables (--primary, --secondary, --muted, etc.)".
- Accessibility requirements include semantic HTML, a proper heading hierarchy (h1 to h2 to h3), aria-labels on interactive elements, and "sufficient color contrast (4.5:1 minimum)".
- Buttons need "Adequate touch targets (min 44x44px)" plus loading and disabled states, and forms need clear labels above inputs with visible focus states.
- Images must use "real placeholder services: Unsplash, placehold.co" and the document says "Never make up image URLs".
- Its quick reference fixes the scales: spacing on a "4px base unit (0.25rem)", animation at "150-400ms, ease-out", and border radius "0.5rem - 1rem (modern), 0 (brutalist)".

## Failure modes this checker watches

**Contrast that fails in the shipped theme.** A design can quote the 4.5:1 rule while its muted foreground on its own background falls short, especially in the dark mode variant nobody rechecked. Low contrast text is the most common accessibility failure in generated UI and the least visible in a screenshot review.

**Workflow skipped, polish faked.** When the layout and theme steps are skipped, the code still arrives, but spacing drifts off the 0.25rem scale, colors appear as one off hex values instead of semantic variables, and the result cannot be rethemed. The deliverable looks designed while carrying none of the system's structure.

**Invented image URLs.** The subject bans made up image URLs, yet generators produce plausible Unsplash style links that resolve to nothing or to an unrelated photo. A page full of broken or wrong images passes a code read and fails the first human open.

**Interactive elements without states or labels.** Icon buttons without aria-labels, inputs with placeholder only labels, missing focus styles, and touch targets under 44px all ship quietly. Each one locks out a class of users the subject's own accessibility section promises to serve.

**Generic blue and hard coded color creep.** The banned #007bff, or any hard coded hex scattered through components instead of the oklch semantic variables, signals the theme layer was bypassed. Dark mode then breaks in patches, because only the variable driven parts invert.

**Responsive in name only.** The subject requires mobile first design with tablet and desktop breakpoints at 768px and 1024px. A page built desktop first, or shipped with breakpoints that were never exercised, collapses or overflows on the phones most visitors actually use, while the desktop screenshot used for approval looks perfect.

## Procedure

1. Ask for the workflow artifacts: the ASCII wireframe and the theme definition. If implementation arrived with neither, record the skipped steps before judging the code.
2. Extract every color used in the delivered code. Confirm colors route through the semantic variables, confirm the variable definitions use oklch where the subject requires it, and confirm #007bff appears nowhere.
3. Compute contrast ratios for the main text, muted text, and primary button pairings in both light and dark mode values. Any pairing under 4.5:1 for normal text fails.
4. Check the spacing values against the 0.25rem base scale and the radius and animation values against the quick reference ranges. List every off scale value.
5. Resolve every image URL in the deliverable. Each must point at a real placeholder service or a real project asset, and must actually load; an invented or dead URL fails.
6. Audit the markup: one h1, heading order without skips, aria-labels on icon only controls, labels above form inputs, visible focus states, and touch targets of at least 44x44px on primary controls.
7. Confirm both modes exist: if the theme defines dark values, check the delivered page actually switches, rather than shipping a light only page with dark variables defined and unused.

8. Test the delivered layout at mobile, tablet (768px), and desktop (1024px) widths, or read the CSS for the mobile first structure and both breakpoints, and note any overflow or overlap the widths reveal.
9. Check animation timings in the code against the planned micro-syntax where one was produced, and against the 150 to 400ms ease-out guidance where none was.

## Verdict form

`SUPERDESIGN-VERIFY: PASS` or `SUPERDESIGN-VERIFY: FAIL <mode> <evidence>`, with fields: workflow artifacts present, color and variable audit, contrast ratios computed per mode, image URLs resolved, accessibility checks, and the evidence for any failure.

## Worked example

An example run: an agent delivers a landing page in the Vercel style dark pattern, wireframe attached, and reports full rule compliance. The checker computes the muted foreground against the background in the shipped variables and gets a ratio under 3:1, and finds two image URLs in Unsplash format that return no image. Verdict: FAIL contrast that fails in the shipped theme and invented image URLs, evidence being the computed ratio and the two dead URLs. The layout praise waits until the text can be read.

Both failures in the example are invisible in a code read and
obvious to the first visitor: text that cannot be read and images
that never arrive. That is the standing lesson for generated UI.
The deliverable is not the code or the screenshot; it is the page
a person opens, and this checker grades that page.

## Limits

This checker verifies the deliverable against the subject's stated rules and measurable minimums. It cannot judge taste: a page can pass every check and still be the wrong design for the audience. It also cannot verify behavior that only appears with real content lengths and real user data, which need a separate pass with production shaped material.

It also cannot verify performance under real assets and networks, or
how the design reads to the audience it was made for. Contrast is
computed from the shipped variable values; if the implementation
renders through opacity, gradients, or images behind text, the
effective contrast needs a rendered check this instrument does not
perform, and the verdict should say so.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "superdesign-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
