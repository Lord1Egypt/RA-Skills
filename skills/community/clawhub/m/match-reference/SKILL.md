---
name: match-reference
description: Matches an effect, animation, page or screen to a reference (a screen recording, screenshots, a live page or app, a design file) until it is a faithful replica, by comparing the same input at the same size and changing one thing at a time. Use when asked to make something look or behave like a reference, to compare against it, or to add the effects a reference shows.
---

# Match a reference

Matching is measurement, not impression. Pull frames or captures, write down what you see and how sure you are, render
yours on the same input, and close the gap one variable at a time. Copy the look and behaviour, not the reference's
assets, code or text, unless its licence allows it.

## The work

1. **List what distorts the reference** before trusting a comparison ([references/distortions.md](references/distortions.md)).
   Reproduce each on your side, or say which comparisons it makes unfair. Shape is often fair where colour is not.
2. **Find the effect** in the reference (its span in a recording, its state on a page) and capture it across every
   setting and interaction shown.
3. **Write what you see.** Mark each point **seen** (name the frame or capture), **inferred** or **unclear**.
   Interactions count as much as pixels: what a drag changes, what plays, what appears.
4. **Render yours** on the same input at the same size and crop. Make one sheet: reference on top, yours below, each
   tile labelled with its settings and render time. Look at 1:1 crops for texture, not only the whole frame.
5. **Change one thing at a time** toward the reference and re-render the sheet after each. Prefer changing defaults and
   ranges to adding settings.
6. **Stop** when the sheet reads as the same effect at a glance and at 1:1. Note what you could not match and why.

## Traps

Video decoding can exhaust memory, saved work can make a changed look a breaking change, and a render that is only
fast on your machine proves nothing: [references/practicalities.md](references/practicalities.md).

## Done when

Every effect the reference shows has a status: **done**, **approximated** or **not possible**. The same change extends
the existing tests with one check of the new look's defining trait and updates the docs that describe it. Sheets are
saved beside a dated report and linked in one summary per finished batch, with timings. Never claim a match you have
not put next to the reference at the same size: compare the way a reader would, with the sheet, not your memory.

Start with the effects the requester cares most about, until they are replicas, then the rest.
Building a design that was picked from options, not matched to a reference: [offer-design-options](../offer-design-options/SKILL.md).

## Read more

- [references/distortions.md](references/distortions.md): before the first comparison.
- [references/practicalities.md](references/practicalities.md): when extracting frames, timing renders, or when the
  effect is stored in saved work.
