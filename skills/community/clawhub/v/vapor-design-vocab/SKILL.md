---
name: vapor-design-vocab
description: Choose a UI pattern, explain its behavior, and test a change when a request about a control, interaction, or layout is ambiguous.
---

# UI design vocabulary for coding agents

1. Name the action the person wants to take. Read the affected view, the project’s instructions, and its tests. Find the closest component the project already uses.
2. Describe who takes the action, what opens or moves, what persists on dismissal, and where focus belongs. Resolve any ambiguity that would change the outcome.
3. If useful, look up the term in the [index of 120 entries and 22 comparisons](https://vapor.town/vocab/llms.txt). Keep private text, paths, and screenshots local.
4. State a test that would fail before the edit. Reproduce the problem, make the change, and repeat the same actions. Also try a neighboring case that should keep working.

## [Popover vs. tooltip](https://vapor.town/vocab/compare/popover-vs-tooltip.md)

A reviewer asks, “Add a little popup to Filter.”

Keep essential instructions visible. For an optional hint, use a tooltip. Give a panel with actions a button that opens it.

If the reviewer wants controls inside the panel, use this request.

> Open a popover from Filter. Include a status field and Reset. Let Tab reach both controls and Escape return to Filter. Show the applied filter count on the closed button.

Open the panel from the keyboard, reach Reset, and press Escape. For the tooltip, move the pointer from the control onto the hint and dismiss it without moving focus.

## Test the result

- Use the project’s browser tests. Include a narrow window and a wide one. For keyboard changes, check entry, traversal, dismissal, and focus after dismissal. For motion, include the reduced-motion preference.
- If the project uses [vlint](https://vapor.town/vlint/docs/quickstart), inspect the rendered page. Replace the example URL with your running page. A look visits the initial state. For a problem that appears after a click or a scroll, reproduce that state in a browser test. Inspect the findings even when the command exits successfully.

```bash
npx vlint look http://127.0.0.1:3000/ --at narrow,phone,desktop
```

In a configured project, `npx vlint check` exits 1 for unaccepted findings. A screenshot cannot tell you what a screen reader announced or which control received a keystroke.

Report the steps you ran, the observed result, the comparison case, and anything you could not test.
