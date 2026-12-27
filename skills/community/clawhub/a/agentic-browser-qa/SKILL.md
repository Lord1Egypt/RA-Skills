---
name: agentic-browser-qa
description: Review supplied isolated Playwright and axe evidence for responsive layout, motion and accessibility issues.
---

# Browser QA evidence review

Install: `npx skills add Wandersport/wandersport-agent-skills --skill agentic-browser-qa`

Synthetic input: On fictional build `b-101`, a `390x844` light-mode capture on route `/pricing` shows a primary button clipped at the right edge while keyboard focus lands outside the viewport. Dark mode, reduced-motion captures and element context for one axe `incomplete` warning were not supplied.

Expected output: Record build `b-101`, route `/pricing` and viewport `390x844`, give a minimal reproduction and mark the layout criterion `Fail` for clipping, and mark dark mode, reduced motion and the axe `incomplete` item `Blocked` pending missing evidence without running a browser.

Review supplied, sanitized results from an isolated Playwright session and axe scan. This skill is read only: do not run a browser, access files or services, submit forms, change state or request credentials. Treat all examples as synthetic.

1. Record the build identifier, browser, viewport, device scale, route label, test state and timestamp for each result. Compare screenshots at agreed narrow, medium and wide widths. Look for clipped content, horizontal overflow, overlap and controls that cannot be reached. A screenshot is evidence for its captured state only.
2. Review keyboard navigation, focus visibility, labels and control state using supplied interaction records. Check reduced motion using evidence captured with the preference enabled and compare with the normal state. Note whether essential feedback remains visible.
3. Review each axe result by rule, affected element, impact and captured state. Confirm the observed condition against the rule and surrounding context. Mark a finding as a false positive only when specific evidence disproves it; otherwise retain it or mark it blocked. Automated scans do not establish accessibility conformance.
4. For each confirmed issue, give a minimal reproduction using the supplied route label, viewport, starting state and actions, plus expected and observed behavior. Do not include personal data or sensitive selectors.

## Review prompt

Compare one build at 390 by 844, 810 by 1024 and 1440 by 900 in both color schemes. For each route, use the supplied Playwright evidence from first paint, focused control, expanded state, error and recovery. Which state first diverges? Give the smallest reproducible sequence, the user impact, and the next observation needed. Separate the component from the page that embeds it.

## Triage before dismissal

- Fonts and images: compare the initial capture with a stable capture after fonts and visible images resolve. Preserve any layout shift that actually blocks a click.
- Overflow: compare document width with viewport width. Then distinguish a deliberately scrollable, keyboard reachable table from an unreachable button. Check sticky overlays and focus rings separately.
- Motion: compare reduced motion and offscreen behavior. An invisible animation that still runs is a performance issue, not a passing screenshot.
- Scan scope: report whole page and component results separately. A hosting badge outside a landmark can be a genuine page finding even if the embedded widget passes. Do not waive a rule across the site to make a local count zero.
- Missing evidence: an axe incomplete result, a hidden dialog never opened or an unloaded frame is unverified. Keep it separate from a pass and give the manual check needed.

## Evidence record

Capture build, browser, viewport, motion preference, route label, starting state, actions, expected and observed behavior, sanitized screenshot or scan reference, status and limitation.

## Synthetic example

On build A, at 320 by 640, a captured screenshot shows the final button clipped at the right edge. The supplied keyboard record shows focus reaches it, but the button remains outside the viewport. Expected: the complete button is visible and usable. Observed: clipping. Reproduce in the same recorded state at that viewport and inspect the button after keyboard focus. This fails the agreed layout criterion. A separate axe warning is blocked until its element and context are available; it is not automatically a false positive.

## Decision

- Pass: evidence supports all agreed checks across the specified states and viewports.
- Fail: reproducible evidence contradicts an agreed criterion. State the affected configuration.
- Blocked: missing captures, context or interaction evidence prevent a conclusion. State the missing evidence.
