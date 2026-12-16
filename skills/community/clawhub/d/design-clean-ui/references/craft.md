# Craft tips for clean UI

Read when building a new screen. Never use a tip to restyle a look the project has approved. [web] marks tips for HTML
pages only.

## Visual

- **Nested corners:** inner radius = outer radius minus the padding, so the gap looks even.
- **Borders:** a see-through dark or light line (about 8-12% opacity) blends into any surface; a fixed grey does not.
- **Palettes:** pick shades in a perceptual space such as OKLCH so equal lightness looks equal; use it to check a ramp,
  not to replace an approved one. Blend gradients there too [web].
- **Icons:** stroke width matches nearby text; one size, one stroke, one set.
- **Dark mode:** show depth with lighter surfaces; shadows barely show. One depth cue per surface.
- **Spacing:** a 4 px grid; same thing, same size. Measure the render: the gap between groups is at least twice the
  largest gap inside one; a label sits nearer its own field than the one above; a heading has more space above than
  below.
- **Colour:** one neutral ramp with three text roles (main, secondary, muted); keep muted text near 4.5:1 contrast.
- **Scroll rows:** fade the edges with a mask so cut-off items look intended.
- **Product shots on white:** a multiply blend makes the white vanish on a tinted page [web].
- **Full-height sections:** `100dvh`, not `100vh`, so phone browser bars do not cut them [web].
- **Grain:** noise over a gradient hides banding; add it only to fix banding.

## Type

- **Tabs:** reserve the bold width so selecting a tab does not shift its neighbours.
- **Links:** underline offset about 0.2em so lines clear descenders [web].
- **Headlines:** scale smoothly with width, not in jumps at breakpoints [web].
- **Quotes:** curly quotes and apostrophes in prose.
- **File names:** shorten in the middle so the extension stays visible; full name on hover and focus.
- **Narrow columns:** automatic hyphenation with the page language set [web], never in checksums and commands.
- **Card titles:** at most two lines with an ellipsis, full text on hover or focus.
- **Weights and numbers:** weights 400-500, 600 for rare emphasis; hierarchy from size and colour; sentence case.
  Tabular figures, one number format per screen, comparable numbers right-aligned with equal decimals.

## Interaction

- **Destructive actions:** Delete sits away from Save and is never the bigger target. A confirming dialog focuses
  Cancel and names the verb on the button ("Delete 3 files").
- **Undo beats "Are you sure?":** do reversible things at once with an undo for a few seconds; confirm only what cannot
  be undone. Closing the window commits the pending action.
- **Hit area, not icon size:** the icon stays small; its clickable zone is about 40 px with a pointer and 44 px for
  touch. A row that acts as one link is clickable as a whole.
- **Questions:** before refining a flow, walk it and list every question the app asks. Reuse an answer it already knows
  if the person can see and correct it. Leave a consequential choice unselected when the app cannot know it.
- **First frame and errors:** the first paint shows saved preferences as soon as they are known; an error keeps what
  the person entered.
- **Feedback timing:** show progress as soon as someone types; show an error when they stop or leave. Respond within
  about 400 ms or show progress.
- **Popups** grow from what opened them, not the screen centre.
- **Optimistic updates:** show the result at once and sync in the background; fall back visibly on failure. Never claim
  "saved" before it is.
- **Input:** accept messy input (spaces, case, pasted formats) and return clean output. Ctrl+Z, Esc and Enter mean what
  they mean elsewhere.

Credit for these tips is in NOTICE.md.
