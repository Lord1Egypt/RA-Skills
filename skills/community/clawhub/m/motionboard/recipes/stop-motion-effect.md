# Stop Motion Effect

Motionboard shot name: Clay Build

Five clay balls roll onto a paper backdrop, bump together and press into one coral clay speaker. The speaker hops twice and two sound arcs pop out, then the clay letters of Pebble drop in beside it and the tagline Sound you can hold. appears.

- Position in a launch film: Product reveal
- Slug: stop-motion-effect
- Preview video: https://media.motionboard.app/clay-build.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/stop-motion-effect/
- Film length: 11s, 1920x1080
- Original reference: Mac mini M6 (YouTube, 0:06) https://www.youtube.com/watch?v=3WpzNmY35S4&t=6s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `clay-build`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Clay balls roll in, bump, and squash together into a little speaker
- It looks like frame-by-frame stop motion, with the clay wobbling a little on every pose
- The speaker hops twice and then clay letters plop down to spell the name

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s at 30fps with poses held at 12 steps per second. Balls roll in 0–2.2s (coral 0–1.15s, teal 0.6–1.5s, yellow 1.0–1.9s, blue 0.7–1.6s, plum 1.3–2.2s); stretch 2.35–2.5s; squish 2.5–3.0s; speaker grows 3.0–4.0s while the balls shrink 3.2–4.1s; colour streaks shrink 3.7–4.5s; fabric band pressed in 4.3–4.8s; ring groove 4.55s and lit ring 4.8–5.05s; hop 1 crouch 5.0–5.25s, flight 5.25–5.65s, landing 5.65s; hop 2 crouch 5.95–6.15s, flight 6.15–6.5s, landing 6.5s; arcs pop at 5.65s and 6.5s and shrink 6.9–7.15s; speaker moves left 6.9–7.3s; letters drop from 7.35s, one every 0.14s, the last landing at 8.32s; tagline steps in 8.2–8.55s; lockup still from 8.75s to 11s |
| Easing | All motion is quantized to 12 steps per second (`floor(t × 12) / 12`). Rolls use `1 − (1 − k)^1.5`; squash and landings are damped cosines, `amp × exp(−7dt) × cos(15dt)`; letters land with `0.25 × exp(−9dt) × cos(14dt)`; the speaker grows with ease-out-back (about 10% overshoot); the squish and the move left use quadratic ease-in-out; hops are parabolas; letters fall with a quadratic ease-in over 0.27s |
| Camera | Locked front camera with no move, everything standing on a floor line at y=720. The backdrop is a vertical gradient from #d9d5cf to #f0eeea with a soft white glow behind the set. The only change in the light is a studio flicker, a #fffaf0 overlay at 1.2–4.2% opacity that changes on every step and stops at 8.6s |
| Subject | Five balls: coral #ff6b4a r100, teal #2fb59f r85, yellow #ffc233 r80, blue #4a86e8 r90, plum #9a5fd0 r95, each with four thumbprint dimples. Pebble speaker: egg-shaped body 512x420px in coral, a darker coral band from 255 to 85px above the floor (#d9593d to #a23519) with 6 rows of dimples 30px apart, a ring of r46 at 338px height with a lit ring in #ffe0b5 (12px stroke). Sound arcs: yellow R330 and teal R420, 24px stroke, centred at (960, 470). Letters P e b b l e in Inter 800 at 170px with a 5px rounded stroke, centred at x 977–1525; tagline Sound you can hold. at 52px, Inter 500, #3a3330, centred at x=1250 with its baseline at y=822 |
| Sync | At each bump the arriving ball squashes 15%, its neighbour 10% 0.083s later and the next one 5% 0.17s later; at 3.0s the coral ball, flattened to 1.3 × 0.62, is swapped for the speaker body at 0.5 × 0.3 (the same 260px width), so the swap hides inside the squish; the arcs pop on the landing steps, 5.65s and 6.5s, and the ring brightens on the same steps; the letters wait until the speaker has landed at 7.3s; the last letter lands at 8.32s and the tagline is complete at 8.55s |
| Style | Warm paper sweep `#d9d5cf` to `#f0eeea`, five clay colours with one coral hero `#ff6b4a`; matte radial-gradient shading with no gloss; one wobble filter (displacement scale 8, base frequency 0.021 and 0.027, 2 octaves, fine surface grain) switched between 8 seeds every step, scale 2 on the letters; hand jitter of ±1.5px, ±1.2px and ±0.6° per object per step; floor shadows blurred 14px with a 4px contact shadow; static paper grain and a vignette at 20% at the edges; Inter 500 tagline |

## Why it works

Stop motion reads as stop motion because of three things, and the film uses all of them. Every pose is held for 2–3 frames (12 poses a second, even though the film plays at 30fps), every pose carries a small hand-placed error in position and angle, and the clay surface changes slightly from pose to pose. The jitter and the wobble filter re-seed on each step, so a ball sitting still still boils a little, the way a real puppet does between frames. The motion has the weight of clay: balls roll in and squash when they hit, the neighbour squashes a beat later, and the hero lands from each hop with a damped squash. The five balls give the build a clear story, a pile of separate colours that is pressed into one coral object; the coral ball is replaced by the speaker body at the moment it is flattest, so the swap hides inside the squish, and colour streaks inside the body show where the other balls went. The speaker has a fabric band with pressed dimples and a lighter clay ring, so it reads as a product made of clay, and the two hops with sound arcs say what the product does. The letters have their own, much weaker wobble so the counters of e and b stay open and the word stays legible. Jitter, boil and flicker stop at 8.6s, so the lockup holds completely still on a paper sweep.

## Prompt

> Build an 11-second, 1920x1080, 30 fps stop-motion clay film called Clay Build for a fictional product, Pebble (a smart speaker). Backdrop: a warm paper sweep, a vertical gradient from #d9d5cf at the top to #f0eeea near the floor, a 20% vignette and a static paper grain (480x270 canvas, scaled up). Floor line y=720; every object gets a 14px blurred shadow and a 4px contact shadow. Draw everything as plasticine in one SVG: matte radial gradients, no gloss, a few thumbprint dimples, and an feTurbulence plus feDisplacementMap filter (baseFrequency 0.021 0.027, 2 octaves, scale 8, fine surface grain) switched between 8 seeds on every step. Drive the film from one draw(t) called from a paused GSAP timeline's onUpdate, with t quantized to 12 steps per second (step = floor(t × 12), t = step / 12), so each pose holds 2–3 frames. Each step adds seeded hand jitter to every object: ±1.5px x, ±1.2px y, ±0.6°. Stop jitter and filter changes at 8.6s. No Math.random, no CSS animations.
> Beat 1, 0–2.5s: five balls roll in. Coral #ff6b4a (r100) from the left 0–1.15s to x=960; teal #2fb59f (r85) from the left 0.6–1.5s to x=775; yellow #ffc233 (r80) from the left 1.0–1.9s to x=610; blue #4a86e8 (r90) from the right 0.7–1.6s to x=1150; plum #9a5fd0 (r95) from the right 1.3–2.2s to x=1335. Ease out with 1 − (1 − k)^1.5, rotating by distance / radius. At each arrival squash the arriving ball by 15%, its neighbour by 10% 0.083s later and the next by 5% 0.17s later, as amp × exp(−7dt) × cos(15dt) over 0.7s, and push the neighbour 12px.
> Beat 2, 2.5–5.0s: stretch the balls up 5% at 2.35–2.5s, then squish them toward the centre to 40% of their distance (width ×1.3, height ×0.62) over 2.5–3.0s. At 3.0s swap the coral ball for the Pebble body (egg-shaped, 512x420px, flat bottom, coral) at scale 0.5 × 0.3 and grow it with ease-out-back over 3.0–4.0s, while the other four balls slide to 12% of their distance and shrink away over 3.2–4.1s. Four colour streaks inside it shrink away over 3.7–4.5s. Press in a darker coral fabric band (255 to 85px above the floor, #d9593d to #a23519, 6 rows of dimples 30px apart) by scaling it from 0 to 1 vertically over 4.3–4.8s; show a dark groove ring (r46, 338px above the floor) at 4.55s and pop a lighter clay ring (#ffe0b5, 12px stroke) into it over 4.8–5.05s.
> Beat 3, 5.0–6.9s: crouch 14% at 5.0–5.25s, hop 170px at 5.25–5.65s (stretch up to 10% in flight), land with a 20% squash (same damped cosine over 0.4s). Crouch 12% at 5.95–6.15s, hop 130px at 6.15–6.5s, land with 16%. A yellow sound arc (radius 330, ±32°, 24px stroke) pops out beside the speaker at 5.65s and a teal one (radius 420, ±28°) at 6.5s, each popping with ease-out-back over 0.3s; the ring brightens to #fff6dc on each landing. Both arcs shrink away over 6.9–7.15s.
> Lockup, 6.9–8.75s: the speaker hops 40px high and moves left to x=598 over 6.9–7.3s, then lands with a 12% squash. After it lands, six letters spelling Pebble (Inter 800, 170px, 5px rounded stroke, clay gradient fills in coral, yellow, teal, blue, plum, coral, centred at x = 977, 1097, 1217, 1339, 1433, 1525) drop 420px onto the floor from 7.35s, one every 0.14s, each falling for 0.27s and landing with a 25% squash. Give the letters their own group with displacement scale 2 so the counters of e and b stay open. Step the tagline Sound you can hold. (Inter 500, 52px, #3a3330, centred at x=1250, baseline y=822) in over 8.2–8.55s. Nothing moves from 8.75s to the end at 11s.

## Often confused with

- [Line Boil Effect](./line-boil-effect.md): Line Boil Effect redraws line art on a low frame rate so the outlines shake; Stop Motion Effect holds shaded clay objects for 2–3 frames and moves them in squashed, stepped poses with a lumpy surface.
- [Dispense Line-up](./dispense-line-up.md): Dispense Line-up is a smooth 3D render of adapters sliding out of a dock on a white sweep; here the objects are hand-posed clay at 12 poses a second, and they roll, merge and hop.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/clay-build/hyperframes.json (318 B)
- https://motionboard.app/source/clay-build/index.html (24.3 KB)
- https://motionboard.app/source/clay-build/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "clay-build/hyperframes.json" "https://motionboard.app/source/clay-build/hyperframes.json"
curl -fsSL --create-dirs -o "clay-build/index.html" "https://motionboard.app/source/clay-build/index.html"
curl -fsSL --create-dirs -o "clay-build/package.json" "https://motionboard.app/source/clay-build/package.json"
```

Read `clay-build/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
