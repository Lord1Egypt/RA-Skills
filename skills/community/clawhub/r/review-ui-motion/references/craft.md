# Motion craft tips

Read when building new motion. A project's own decisions come first. [web] marks tips for HTML pages only.

## Entrances and presses

- Entrances start from scale 0.97 and opacity 0, never scale 0.
- A pressed button shrinks to about 0.97 for about 150 ms with ease-out and returns on release. Hover on a card or
  button changes colour or surface, not size.
- Rise distance on enter 6-12 px; stagger 40-60 ms, at most six items.

## Drags and flicks

- On release, hand off to a spring that keeps the release velocity, not a fixed-length ease. No bounce for plain UI.
- Past the end of a scroll row or carousel, resistance grows the further you pull, then it springs back.
- Multi-step flows slide the next step in from the direction of travel, not a crossfade.

## Feedback

- Wrong input: a short horizontal shake of the field (about 360 ms, shrinking swing) plus error text and a shape or
  icon, never red alone. Under reduced motion skip the shake; the text still shows.
- Icon swaps: blur the outgoing icon slightly (about 4 px) while it fades, so it reads as one icon becoming another.

## Stability

- A popover closed and reopened before it finishes exiting continues from its current position and opacity; focus and
  hit targets follow what is visible. Two parts of one surface (a tooltip and its arrow) share timing. In CSS, name the
  transitioned properties so later style changes stay immediate.
- Move things with transform, never top or left: layout properties repaint every frame. In UIs that redraw everything
  each frame, animate an offset or alpha and do not relayout.
- Height-auto accordions [web]: `interpolate-size: allow-keywords` lets height animate to auto. In apps, animate a clip
  or opacity and reserve the final size.
- Theme switch: turn transitions off while the theme changes, then restore them [web]. In apps, swap the palette in
  one frame.

## Tooltips

Delay only the first tooltip; once one is open, show the next instantly as the pointer moves along. Tooltips also open
on keyboard focus.

## Timing

- Pending work: pressed state on the same frame and the trigger disabled at once (no double submit). A spinner or
  "Saving..." only after about 300 ms, then kept at least 500 ms, so quick work flashes nothing and slow work does not
  flicker. Acknowledge a click within one frame; respond within 400 ms or show progress.
- UI animations under 300 ms. Hover, press and toggles 120-180 ms; menus and tooltips 160-220 ms; entrances 300-500 ms.
- One easing curve for the whole UI, for example `cubic-bezier(0.22, 1, 0.36, 1)`. Never constant speed.

## Playful moments only

Anticipation (a small pull back before a big move), follow-through (a light settle) and squash or stretch belong to
rewards such as a finished export. Never on routine controls, and never when they delay the next action. Draw the eye
to one thing at a time.

Credit for these tips is in NOTICE.md.
