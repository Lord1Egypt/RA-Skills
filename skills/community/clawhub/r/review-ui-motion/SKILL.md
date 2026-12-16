---
name: review-ui-motion
description: Reviews and builds motion in an app or site (animations, clips, hover effects, scroll entrances, transitions) so each has a reason, never jumps or blocks, respects reduced motion and stays fast, and finds the bad frame by plotting frame-to-frame differences. Use when adding or changing motion, when something feels glitchy, jumpy, flickery or slow, or before shipping a page or screen that moves.
---

# Review UI motion

This checks how motion behaves, not how much there is: the project decides the amount.

## For each moving thing

- **It has a reason:** it shows an effect or a change, or gives feedback. Things used many times a day, keyboard
  actions and status updates do not animate.
- **It never moves the layout.** Animate transform and opacity, and overlay new things instead of inserting them. A
  hover clip inserted above a picture makes the grid jump; laid over it and faded in, nothing moves.
- **Interrupted, reversed or repeated quickly, it continues from where it is.** Off screen it pauses and loads nothing
  until seen.
- **Hover effects exist only where hover exists** (a pointer) and are never stuck after a tap.
- **No controls are drawn for the motion itself.** A click on a playing clip pauses or plays it; a keyboard control
  shows only on focus.
- **Reduced motion** (the system setting): content appears at once and still, and nothing stays hidden waiting for an
  entrance. A sign of running work (spinner, progress) keeps moving, since a frozen one reads as a hang.
- **Nothing meant to enter is visible before its entrance, and nothing stays hidden if the script fails.**

## Traps

- Judging a clip by watching it. Drive the motion from a controllable clock, capture every frame on a private or
  virtual display, and plot the pixel difference between neighbouring frames: a jump is a spike, a stall a flat line.
  Look only at frames around each spike. Capture is heavy work: one at a time.
- Speed: measure the moving page or screen before and after, on the slowest machine it must run on
  ([measure-performance](../measure-performance/SKILL.md)). Look for work repeated every frame, off-screen work and
  large media; shrink files without losing quality.

## Done when

You recorded the moving parts (a short clip or a frame sheet), went through the list above for each, and reported
file, behaviour and fix. After any change, the reduced-motion and keyboard paths were checked again.

## Read more

- [references/craft.md](references/craft.md): when building new motion, for timings, presses, entrances, springs,
  tooltips and theme switches. It never overrides a project's own decisions.

## Credit

Ideas adapted, in new words, from Emil Kowalski's animation skills (MIT) and Charles Liu's polish and UX-animation
skills (MIT), plus timing guidance from charles-unslop (CC BY 4.0). Changes: reworded, condensed and merged; their
shadow, backdrop and gesture advice is not adopted. Not endorsed by the authors. See NOTICE.md.
