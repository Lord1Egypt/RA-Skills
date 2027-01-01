# Interactions that serve a learning task

Choose the smallest interaction that makes the requested action possible. Prefer a working native control. Preserve a text equivalent. For an ordinary answer, a diagram, trace or short conversation may be sufficient.

| Interaction | Behavior to preserve | Text equivalent |
| --- | --- | --- |
| Chapter navigator and cards | Original order and IDs, current position, example near each concept | Numbered outline and section references |
| Local annotation or comparison | Anchor the excerpt, keep the parent task, preserve source wording | Quoted cue with a short answer and a return point |
| Recall or cloze card | Front shows the cue, reveal shows the target and context. Allow another attempt. | One prompt per turn or a separated key |
| Matching or ordering | Offer keyboard selection in addition to any dragging. Check alternatives. | Pair or order labeled IDs |
| Choice or fill-in | Validate the key and variants first. Disclose single vs multiple selections. | Numbered choices or a typed reply |
| Short, open or creative response | Accept free input. Use criteria and evidence rather than literal string grading. | A written response and a self-check or tutor review |
| Exercise set | Jump by ID, step forward/back, reveal only this item, mark for review | Numbered items with an independent answer area |
| Process, algorithm or timeline | Stable landmarks, one state change, previous, next, reset | Aligned trace of state and effect |
| Parameter, geometry or simulation | State units, domain and assumptions. Recompute from input and expose numerical results. | Several calculated examples or a new value supplied in chat |
| Work comparison or review | Align versions, mark specific changes and preserve attempts | Before/after extracts with evidence and next checks |

## For a genuine experiment

Give the learner a prediction to make before operating the control. Explain which input changes and which conditions remain fixed. Show the observed result, explain the mechanism and allow another trial. Label a simulation, approximation or prerecorded demonstration honestly.

When arbitrary input is promised, calculate results from the model. Check minimum, maximum, intermediate and reset states against an independent calculation. Verify axes, scales, units, constraints and meaningful precision. Provide an accessible alternative to mouse input and text equivalents for essential changes.

## Adapting the offline template

Use the interactive lesson asset only for a requested standalone page or a host that can actually render it. It is a complete example with a fixed-perimeter garden, a slider, step navigation and three open practice tasks. No installation or remote resources are required.

1. Copy the template to the requested output. Replace the language, title, subject, intro, diagrams, `steps`, `draw()`, units, input limits, reset values, accessible descriptions and no-script text as a coherent whole. Keep the paper exercise aligned with the model. Reveal controls only once they work.
2. Replace `questions` with original IDs, prompts, hints and solutions. Use at least one item when retaining practice. Preserve learner text as text. Escape embedded data for its destination and never insert unsanitized source markup or run supplied scripts.
3. Exercise the page on a narrow and a wide viewport. Switch items after entering text, opening one solution and flagging another item. Check that keyboard navigation moves focus to the new prompt and then the answer field. Check legibility, label placement, reset, offline behavior and the paper version with scripts disabled.
4. State the actual persistence boundary. This example holds responses in the current page only. Revealing a solution and closing it still counts as seeing it. A typed response is ungraded. A self-check page includes the key in its source and is unsuitable for a sealed exam.

When a true exam requires delayed answers, keep the key out of the delivered question artifact entirely. In a single-turn environment, provide a separate key only when requested.
