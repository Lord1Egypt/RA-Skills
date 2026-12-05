# Evidence-first audit rubric

Use priorities, not a fake aesthetic score. A screen can be visually distinctive and still unusable.

| Dimension | Observable evidence | Preferred acceptance check |
|---|---|---|
| Primary task | Competing CTAs, buried action, misleading navigation | Intended action discoverable; safe journey works |
| Specificity | Generic claims, irrelevant decoration, fabricated proof | Copy/assets explain the actual product without unsupported claims |
| Hierarchy | Everything same weight, oversized headings, repeated cards | Clear reading order; primary versus secondary actions distinguishable |
| Density | Empty dashboard acreage or illegible crowded table | Key data scannable at target viewport; essential fields retained |
| Tokens | Arbitrary gaps, duplicate colors, mixed icons | Affected components reuse existing roles/tokens |
| States | No focus/loading/errors; stale numbers look live | Keyboard and affected states exercised safely |
| Responsive | Clipping, hidden labels, overlays cover actions | Narrow/wide/breakpoint checks show usable content |
| Accessibility | Missing names, low contrast, color-only status | Semantics/keyboard/contrast checks have actual evidence |

P0: blocked or unsafe core task, misleading critical state. P1: substantial usability/accessibility failure. P2: coherence and polish. Label subjective style preference as preference, not P0.

Record at most five findings:
- Evidence: component/path and observed screen detail.
- Impact: user task affected.
- Priority: P0/P1/P2 with reason.
- Correction: smallest coherent repair.
- Acceptance: specific test and result, or not yet executed.

Avoid “slop score: 8/10” and claims that hierarchy is measurably improved without an actual study. If asked for a rating, define its subjective nature and anchors first.
