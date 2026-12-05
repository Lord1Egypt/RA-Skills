# Brand rules

Fill in one section per brand before writing its first prompt (template in §2, worked example in §3). A brand
section applies only to that brand. The general product rules in §1 apply to every brand and are part of the
method: keep them as they are.

## 1. General product rules (every brand)
1. **Never describe the product's look**, anywhere: not in prompts, not in notes, not in shot descriptions. No
   shape, colour, material, size words, parts, buttons, and no category word ("vacuum", "serum", "mask"). A
   described product gets drawn wrong, and a category word gets the model's own idea of that category.
   Prompts say "the product", tied to its tag or photo (SKILL.md rules 18, 27, 37).
2. **The product comes only from real photos and real footage**, attached as references. Never a generated
   picture of the product, unless the user approved it as a reference. Crop real faces and jewellery out of
   use photos before attaching them.
3. **Tag it `@Product`** (`@Product <<<product ref>>>`). Add `@ProductUse` only if the brand needs a separate
   in-use reference; no other variants. Real photos of the product in use, attached for placement, are tagged
   by what they show (`@Use-Side`, `@Use-Hand`) and used for placement only: "Take only the product's
   placement from @Use-Side."
4. **Choose the angle where it reads unmistakably.** Look at the real photos and pick the view that could only
   be this product. If a straight-on view could read as something else, show it from the side, or from the
   three-quarter view where its working part shows. Write that angle into the brand section and keep it in
   every shot.
5. **Product motion comes from real footage**: motion control, with the same real clip on the video model's
   `video-reference` input. Never describe how it moves, and never invent it inside a 3D render. Build the
   start image from frame 0 of that clip (SKILL.md rule 27, skeleton A3). An action with no real clip yet is
   not shown until there is one.
6. **Placement and use facts are fine** in words: where it sits, how it is held, what the person does with it
   ("on the pillow beside her", "she holds it at chest height"). Write placement, never appearance.
7. **No effect the real product does not make**: no glow, no heat colour, no sparkle, no sound it doesn't
   make. Decide per brand whether its real sound is heard; if not, product clips run with sound effects off
   (`withSoundEffects: false`).
8. **Labels and other brands.** The front label faces the lens; a back or ingredients panel never does. The
   product's name on screen is spelled exactly as the brand writes it. Other brands' wordmarks stay off props;
   a receipt or box from elsewhere reads as a plain generic description.
9. **Claims discipline.** Figures and testimonials go in on-screen captions, with approved numbers only. A
   figure from one study is attributed ("one study put it at around ..."), never stated as fact. Say plainly
   what the product is not, and show its limits honestly; "after" states stay plausible and modest. Quotes
   presented as customer words must be real.
10. **Platform rules (paid social default).** No medical claims, no timed results ("in 7 days"), no body
    before/after pictures (show change through mood, posture, routine or a 3D illustration instead), no
    engagement bait ("comment below"). Where the platform or local law requires an AI disclosure, use the
    platform's own label or the ad's primary text, and ask the user. Tighten or loosen these per brand and
    platform.

## 2. Template: your brand
Copy this block once per brand and fill in every line. Write "none" where a line doesn't apply; delete
nothing.

```
### Brand: <the product in plain words, e.g. "the sleep mask">
- Tags: @Product = <which real photo>. @ProductUse = <which photo, or "none">. Use photos: @Use-<what it shows> = <file>.
- Real references on file: photos <file names, angles>; footage <file names, length, what each one shows>.
- How it is used (placement facts only): <where it sits, how it is held, what the person does>.
- The angle where it reads unmistakably: <view>. Angles that read as something else: <views to avoid>.
- Motion: <which real clip covers which action>. Actions with no clip yet: <list; not shown until filmed>.
- Sound: <its real sound heard, or sound effects off in product clips>.
- Never show: <...>.
- Never say (on screen, in lines, in prompts): <...>.
- Words for its parts (notes and captions only; prompts say "the product"): <the brand's words; words to avoid>.
- Claims allowed, exact wording, and where each may go (spoken / caption / nowhere): <...>.
- Platform rules: <start from §1 rule 10; add the brand's own>.
- The problem it solves, as it looks on a person (mild, everyday): <...>.
- What "after" may look like: <...>.
- Recurring props (prop sheets, never the product): <...>.
- Rules learned on this brand: <the learning loop adds them here>.
```

## 3. Worked example: a skincare serum
The facts below are illustrative. They show how a finished section reads.

### Brand: the serum
- **Tags:** `@Product` = the front photo of the closed bottle, label to the lens (`refs\product\front.jpg`).
  `@ProductUse`: none. Use photos: `@Use-Palm` = the dropper held over an open palm, side view
  (`refs\use\palm-side.jpg`, rings cropped out); `@Use-Shelf` = the bottle standing on a bathroom shelf
  (`refs\use\shelf.jpg`).
- **Real references on file:** photos: front, three-quarter, dropper out (`refs\product\`). Footage:
  `drops-to-palm.mp4` (10 s, side view: three drops fall from the dropper into a palm); `press-in.mp4` (12 s,
  front view: fingertips press the serum into both cheeks).
- **How it is used:** after washing, morning and night. Three drops from the dropper into the palm, then
  pressed into the cheeks, forehead and chin with the fingertips. The bottle lives on the bathroom shelf or
  the bedside table.
- **The angle where it reads unmistakably:** three-quarter, the label toward the lens, the dropper cap fully
  in view. **Angles that read as something else:** top-down (the cap reads as any bottle top); straight-on
  against white tiles (the clear glass disappears).
- **Motion:** `drops-to-palm.mp4` covers the drops; `press-in.mp4` covers the pressing. **Actions with no clip
  yet:** opening the bottle; not shown until filmed.
- **Sound:** sound effects off in product clips; the room's own sound in every other shot.
- **Never show:** the dropper touching the skin; the serum on broken, irritated or sunburnt skin; side-by-side
  before/after skin close-ups; a clinic, a lab coat or anything that reads as treatment.
- **Never say:** "cures", "treats", "heals", "repairs", "removes wrinkles", "clinically proven" (unless the user
  supplies the study), any timed result ("in 7 days", "overnight").
- **Words for its parts:** "the bottle", "the dropper" in notes and captions; prompts say "the product".
- **Claims allowed:** "lightweight" and "absorbs quickly" (spoken or caption); "fragrance-free" (caption, as
  printed on the label); any number only in a caption, from the approved claims list, with its source.
- **Platform rules:** §1 rule 10 as written. Change in the skin shows through routine and mood (she finishes
  her routine in seconds, touches her cheek and smiles), never through a before/after picture.
- **The problem, as it looks on a person:** dull, slightly dry skin after a long week: a few dry flakes beside
  the nose, faint redness across the cheeks, tired eyes. Mild and everyday (SKILL.md rule 31).
- **What "after" may look like:** the same face, a little fresher: an easy expression, the routine done
  quickly. No visible transformation of the skin.
- **Recurring props:** `@Props` = a white towelling headband, a cotton hand towel, a ceramic toothbrush cup, a
  plain hair clip (one prop sheet, no brand marks).
- **Rules learned on this brand:** none yet.

## 4. Rules learned across brands
The learning loop (SKILL.md §9) adds a rule here when the user confirms it holds for every brand. One line
each, in the present tense, with its cause.
- none yet
