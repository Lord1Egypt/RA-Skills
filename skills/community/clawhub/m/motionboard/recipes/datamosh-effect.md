# Datamosh Effect

Motionboard shot name: Mosh Smear

A dark Spool editor with a sunset preview and a colourful timeline drops to coarse blocks while a large orange-pink orb sweeps in from the left. The editor's pixels melt and stream along the orb's path in coloured trails until a clean teal frame cuts in, the orb settles under the headline Make it move., and the Spool lockup follows.

- Position in a launch film: Transitions
- Slug: datamosh-effect
- Preview video: https://media.motionboard.app/mosh-smear.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/datamosh-effect/
- Film length: 11s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `mosh-smear`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The old screen melts and streams along the path of the ball that sweeps in
- It looks like a corrupted video where the previous shot gets dragged by the next shot's movement
- A smeared, blocky cut that snaps clean when the new shot lands

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Editor UI fades in 0–0.6s, clips grow 0.4–1.7s, title Spool rises 0.9–1.6s, playhead runs 0.2–3.2s; the frame steps down to 480x270 at 3.0–3.2s; smear 3.2–5.4s (66 steps at 30 fps); hard cut to the clean scene B at 5.4s; orb returns to centre 5.4–6.5s; headline rises 5.6–6.05s and leaves 7.5–7.8s; orb is drawn into the mark spot 7.45–7.8s; lockup arrives 7.85–8.6s and holds to the end |
| Easing | The orb's sweep uses a quarter sine, x = −150 + 1650 × sin(u·π/2), with the arc y = 540 − 150 × sin(u·π), so its speed is highest at 3.2s and zero at 5.4s; the return uses cubic in-out over 1.1s; headline, mark, wordmark and tagline use expo.out; the headline exit uses power2.in; panels and clips grow with cubic ease-out; the smear has no easing because it is a step-by-step simulation |
| Camera | Locked camera. The smear buffer is 480x270 with 8x8 blocks (a 60x34 grid), drawn to the 1920x1080 canvas at 4x with smoothing off, so each block reads as a 32x32px tile. Block vector = orb velocity per step × a weight that is 1 inside the orb's 65px radius and falls with smoothstep to 0 at 1.9 radii, plus a drift of 0.35 + 0.35 × sin(row × 0.45 + step × 0.21) px in x and 0.18 × sin(column × 0.31 − step × 0.17) px in y, plus a swirl of 0.5 + 0.12 × speed px. The preview inside scene A zooms 1.00 to 1.04 over 0–3.2s |
| Subject | Scene A: a dark editor with a 76px top bar, a 420px media bin of six gradient thumbnails, a 1000x562px sunset preview with Spool at 150px, a 420px inspector with four sliders, and a timeline of V2, V1 and A1 tracks with 84px clips. Scene B: a glossy orange-pink orb of 520px diameter (65px in the buffer) with a white play mark that rolls with it, a floor shadow and six soft bokeh circles on a teal gradient. Headline Make it move. at 124px; lockup mark 150px, wordmark 140px, tagline 44px |
| Sync | The smear starts on the frame the orb's path starts (3.2s) and its footprint is the orb's own 520px circle, so the melted trail follows the orb across the frame; the orb's colour bleeds in as the steps grow (alpha 0.06 rising to 0.40) and a teal tint reaches 16% by the end; the clean cut at 5.4s lands when the orb's speed is zero; the headline rises 0.2s after the cut; the lockup starts 0.05s after the orb has gone |
| Style | Editor background `#09090c` with one orange-pink accent gradient `#ff8a3d` to `#ff3d86`; scene B teal `#0b8a92`, `#08737f`, `#065766`; Inter throughout, headline and wordmark weight 800; grain on a 480x270 canvas at 6% opacity, re-rolled every 1/15s and frozen after 8.6s; vignette reaching 24% black at the edges |

## Why it works

A datamosh happens when a decoder loses the keyframe of a new shot: it keeps the old picture and moves its blocks by the new shot's motion vectors. This film simulates exactly that, so it is block motion compensation without a new keyframe and never a crossfade. The last clean frame of the editor is stepped down to 480x270 and split into 8x8 blocks; each frame after the start applies one more step, and in every step each block copies from where its motion vector points, using the orb's own velocity where the orb is and a small drift with a slight swirl elsewhere. The old pixels therefore stream along the orb's route and melt into coloured trails in the shape of its motion. The orb's colour bleeds into its footprint a little more each step, so its silhouette starts to show through the smear before the picture changes. The end is a single hard cut to the clean new shot, which is the I-frame arriving, and the contrast between a coarse torn frame and a sharp one is what sells the cut. Every step is a pure function of the timeline time with seeded rounding, so any frame can be rendered on its own. There is one accent gradient, orange to pink, against a dark editor and a teal scene.

## Prompt

> Build an 11-second, 1920x1080, 30 fps product film called Mosh Smear for a fictional product, Spool (a video editing app). Draw everything on one 1920x1080 canvas that is redrawn from timeline time in an onUpdate of a paused GSAP timeline; seed all randomness from an integer hash, never Math.random. Scene A (0–3.2s) is a dark editor on #09090c: a top bar with the Spool mark, a 420px media bin of six gradient thumbnails, a 1000x562px sunset preview with the title Spool at 150px, a 420px inspector with four sliders and colour swatches, and a timeline with V2, V1 and A1 tracks of colourful clips that grow in over 0.4–1.7s while a playhead runs from x=220 to x=1120. Scene B is a teal gradient (#0b8a92, #08737f, #065766) with a glossy orange-pink orb of 520px diameter, a floor shadow and a white play mark that rolls with it. The orb path for 3.2–5.4s is x = −150 + 1650 × sin(u·π/2), y = 540 − 150 × sin(u·π), u from 0 to 1; after 5.4s it returns to (960, 450) over 1.1s with cubic in-out. The transition is a real motion-vector smear and never a crossfade. At 3.0–3.2s step the frame down to a 480x270 copy of scene A. From 3.2s, for frame k = round((t − 3.2) × 30), start from that copy and apply k steps (recompute from the start, or continue from the cached previous frame). In each step split the 480x270 buffer into 8x8 blocks (60x34) and copy every block from the previous buffer at (x − vx, y − vy), clamped at the edges. The vector is the orb's velocity for that step (its position at the step's time minus one step earlier, divided by 4) times a weight that is 1 inside the orb's 65px radius and falls with smoothstep to 0 at 1.9 radii, plus a drift of 0.35 + 0.35 × sin(row × 0.45 + step × 0.21) px in x and 0.18 × sin(column × 0.31 − step × 0.17) px in y, plus a swirl around the orb of 0.5 + 0.12 × speed px. Round vectors with a seeded hash so fractions average out. After each step blend the orb's shaded colour into the pixels inside its footprint with alpha 0.06 + 0.34 × (step / 66)^1.4, and tint the displayed frame toward teal (14, 150, 156) by up to 16%. Draw the buffer to the canvas at 4x with image smoothing off. At 5.4s hard-cut to the clean full-resolution scene B. The headline Make it move. (124px, weight 800, white) rises in at 5.6–6.05s with expo.out and leaves at 7.5–7.8s. At 7.45–7.8s the orb shrinks to nothing while moving to the lockup's mark position. The lockup (mark 150px, Spool at 140px, tagline Edit at the speed of thought. at 44px) arrives 7.85–8.6s with expo.out and then holds completely still to 11s. Add a 480x270 grain canvas scaled up at 6% opacity (new pattern every 1/15s, frozen after 8.6s) and a vignette reaching 24% black.

## Often confused with

- [Pixel Transition](./pixel-transition.md): Pixel Transition flips square blocks on a fixed schedule, and each block shows scene A or scene B. In Mosh Smear the old picture's pixels are copied along the new shot's motion, so its colours stream and melt before one clean cut.
- [Whip Pan Transition](./whip-pan-transition.md): Whip Pan Transition is one camera move with a horizontal motion blur between two devices. Mosh Smear leaves blocky, torn pixel trails that follow a moving object, and it ends in a hard cut to a clean frame.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/mosh-smear/hyperframes.json (318 B)
- https://motionboard.app/source/mosh-smear/index.html (26.1 KB)
- https://motionboard.app/source/mosh-smear/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "mosh-smear/hyperframes.json" "https://motionboard.app/source/mosh-smear/hyperframes.json"
curl -fsSL --create-dirs -o "mosh-smear/index.html" "https://motionboard.app/source/mosh-smear/index.html"
curl -fsSL --create-dirs -o "mosh-smear/package.json" "https://motionboard.app/source/mosh-smear/package.json"
```

Read `mosh-smear/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
