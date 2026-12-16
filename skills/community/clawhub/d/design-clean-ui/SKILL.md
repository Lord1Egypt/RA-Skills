---
name: design-clean-ui
description: Designs and simplifies app screens, tools, dashboards, game HUDs and pages so the person's work leads - fewer controls, contextual and progressive disclosure, plain labels, live feedback, nothing that jumps or resizes. Use when designing visible UI, or when a screen is cluttered, busy, hard to scan, or a popup or panel is in the way.
---

# Design clean UI

Let the person's work lead, simplify how things are presented, and never remove what the tool can do. The project's
approved look and style guide win over any tip here (look in its instructions, Project facts). Generic-looking choices
and copy: [remove-ai-look](../remove-ai-look/SKILL.md). Moving parts: [review-ui-motion](../review-ui-motion/SKILL.md).

## Design around the task

- Find what the person does here and what they must see or act on now. Take it from the brief and the product; ask only
  when the answer would change the design.
- Start from the content or activity. Placement, grouping, previews and direct manipulation explain before text does;
  in a game, prefer cues in the world.
- Frequent actions stay at hand. Rare controls live in a named panel or menu, or appear when their object is selected,
  and stay findable.
- Every heading, bar, icon, border and sentence earns its place; cut repeated instructions and containers that add no
  hierarchy.

## Words and state

Short action names, one word per thing, an accessible name on every icon control, state next to what it describes and
never by colour alone. Details: [references/words-and-state.md](references/words-and-state.md).

## Stability and access

- Nothing the person did not ask for moves, opens or resizes: reserve space for hints and new values.
- Changes show while the person makes them: a value edited in a popover updates the work at once.
- Overlays fit the smallest supported window, close on an outside click and on Esc, and never cover the next action.
- Keep visible keyboard focus (shown when keys move focus, hidden after a pointer press), comfortable hit targets and
  alternatives to gestures. Quiet does not mean tiny or low-contrast.

## Traps

- Cut competing chrome, not the work's character: keep the requested palette, bold type and identity.
- Design and judge at the sizes people really use. For the smallest supported window, only check that nothing is cut
  off or unreachable; do not rearrange a good layout for it.
- Hiding everything is not progressive disclosure: routine actions behind extra clicks only look sparse.
- Check icons at 16, 20 and 24 px, each system the product ships to, and a high-contrast setting.

## Done when

On the rendered screen at real size, after five seconds you can say its job and its one main action, and shrunk or in
greyscale that action still stands out. You walked the main task, finding a rare action, and recovering from a
failure, and fixed any ambiguity or extra step the simplification added. If you cannot render it, say so. Then run
[remove-ai-look](../remove-ai-look/SKILL.md) and [stress-test-ui](../stress-test-ui/SKILL.md).

## Read more

- [references/words-and-state.md](references/words-and-state.md): when naming controls, writing labels or tooltips,
  choosing a control type or showing state.
- [references/craft.md](references/craft.md): when building a new screen, for measurable tips on spacing, corners,
  type, destructive actions and first paint.

## Credit

Ideas adapted, in new words, from Impeccable (Apache-2.0), Anthropic's frontend-design skill (Apache-2.0), Vercel's web
interface guidelines and Charles Liu's design skills (MIT). See NOTICE.md.
