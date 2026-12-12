# Netflix Intro

Motionboard shot name: Ribbon Intro

A violet letter K builds from three folded ribbon strokes. The camera dives into the stem, which splits into thin vertical strands of light that turn from violet to a full spectrum and streak across the frame. The strands lock into a colour bar, the camera pulls back to show the K again, and the Kite lockup holds at the end.

- Position in a launch film: Opening
- Slug: netflix-intro
- Preview video: https://media.motionboard.app/ribbon-intro.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/netflix-intro/
- Film length: 10.5s, 1920x1080
- Original reference: Netflix (YouTube, 0:00) https://www.youtube.com/watch?v=GV3HUDMQ-F8

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `ribbon-intro`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The logo gets bigger until the camera is inside one stroke of it
- One stripe of the logo breaks into hundreds of thin coloured light lines
- The coloured lines settle into a bar and the camera pulls back to show the logo again

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.5s. Stem rises 0.35–1.25s, arm unfolds 1.05–1.9s, leg unfolds 1.55–2.3s; light sheen crosses the K 2.3–3.1s; dive into the stem 3.0–4.5s; the stem fill breaks into strands 3.65–4.35s; violet turns to full spectrum 4.35–5.6s; strands streak and travel 4.4–6.4s; strands lock into a colour bar 6.4–7.0s with a white flash at 6.95–7.4s; pull-back to the K 7.0–7.85s; spectrum cools to violet 7.55–8.05s; wordmark 7.7–8.15s, tagline and spectrum rule 7.85–8.3s; lockup holds 8.3–10.5s with one soft sheen over the K at 8.6–9.5s |
| Easing | Stroke rise and unfold use expo.out; the 3D yaw uses expo.out; the dive is a cubic in-out (power3.inOut) on the logarithm of the zoom; the colour change and strand travel use power2.inOut; the lock into the colour bar uses power3.inOut; the pull-back is a quartic out (power4.out) on the logarithm of the zoom; the sheens and the cooling use power2.inOut; wordmark and tagline use power3.out for opacity and expo.out for the slide; the light streaks move linearly |
| Camera | Locked camera until 3.0s with a slow push from 0.9x to 1.0x over 0.2–3.0s. The K starts yawed 0.7 rad (about 40°) with 1400px perspective and levels out by 2.6s. The dive scales 1x to 16.4x over 3.0–4.5s toward a point in the middle of the stem, panning in screen-linear steps so the point stays on its line to the frame centre. The camera holds at 16.4x from 4.5s to 7.0s, then pulls back to 0.54x over 7.0–7.85s and lands with the K centre at x=718px so the wordmark fits to its right |
| Subject | A K of three ribbon strokes in a 440x560 box: stem 120px wide, arm and leg each about 115–120px wide, each stroke with a lit face and a darker fold face split at 58% of its width. Inside the stem, 64 main strands and 24 extra strands, 4–40px wide at 16.4x (0.2–2% of the stem width, extras 30% thinner), and 28 light streaks 2–5.5px wide and 220–740px long moving 1200–4000px/s. The colour bar is 64 contiguous bars of about 31px. Wordmark Kite at 232px, tagline Everything worth watching. at 44px, a 200x6px spectrum rule |
| Sync | Strands start to fade in at 3.65s, about 2.5x into the dive, and the stem is full of them when the dive lands at 4.5s; the colour change starts 0.15s before the landing. Streaks enter at 4.6–5.2s and leave at 6.2–6.8s. The flash peaks at 7.05s on the frame where the pull-back begins, so the cut from bar to K reads as one move. The cooling to violet starts at 7.55s while the pull-back is still settling, and the wordmark starts at 7.7s |
| Style | Background `#050507`, one brand colour violet `#6a4bff` (strokes in `#8466ff` to `#27187a`) and a spectrum from hue 262° down to -38° at 94% saturation and 55% lightness used only inside the dive; Inter 800 for the wordmark, tagline `#bdb7dd`; strands painted opaque over each other with a narrow additive glow at 16% opacity and a thin hot core on peaking strands; grain at 7% opacity, a vignette reaching 50% at the edges and a violet bloom at 13–16% |

## Why it works

The mark is its own tunnel. The K is made of ribbon strokes, so the dive has a surface to fall into: the camera scales into the stem until the stem is the whole frame, and the thin strands that appear are the stem's own fill coming apart. A dive on a flat logo would have nothing to split. The strands carry the film's only colour change, violet to a full spectrum, and the change starts 0.15s before the dive lands, so the eye is already looking at colour when the camera stops. The spectrum stays readable because the strands are painted opaque over each other with a narrow glow and a thin hot core, and 40–50% of the frame stays dark between them; strands that add up to white would turn the middle of the film into a flat wash. Light streaks cross at 1200–4000px/s so the screen keeps moving while the strands travel. The 64 strands then slide into 64 equal bars, a clean colour bar that reads as a pause, and the white flash lands on the frame where the pull-back starts. The pull-back shows that the bar was the stem all along, and arm and leg appear in the same colours before the whole mark cools to violet. That gives the lockup one brand colour, a violet K, and the spectrum belongs only to the dive.

## Prompt

> Build a 10.5-second, 1920x1080, 30 fps dark intro called Ribbon Intro for a fictional streaming app, Kite. Background #050507, brand colour violet #6a4bff, font Inter. Draw everything on one canvas 2D element redrawn by a single render(t) driven by one linear proxy tween from 0 to 10.5s, with a seeded mulberry32 PRNG and no CSS animations. The mark is a letter K built from three ribbon strokes in a 440x560 box, each a parallelogram with a lit face and a darker fold face split at 58% of its width: stem x -200..-80, y -280..280; arm from (-80,40)-(40,40) up to (120,-280)-(240,-280); leg from (-52,0)-(62,0) down to (96,280)-(210,280). Tones: stem #8466ff #6244f2 #3b25ab #27187a, arm lighter, leg darker, with a dark shade where each stroke starts. Timeline: stem rises 0.35–1.25s, arm unfolds 1.05–1.9s, leg unfolds 1.55–2.3s (expo.out, revealed along each stroke's length). Yaw the K 0.7 rad to 0 over 0.1–2.6s with 1400px perspective, push the camera 0.9x to 1.0x over 0.2–3.0s, cross the K with a light sheen 2.3–3.1s. Dive 3.0–4.5s: zoom 1x to 16.4x with a power3.inOut on the logarithm of the zoom, panning toward the middle of the stem so the stem is 1968px wide, the full frame, at the end. Inside the stem, draw 64 vertical strands (plus 24 extra strands 30% thinner) in screen space inside the stem rectangle, widths 4–40px at 16.4x, each with its own depth, shimmer phase and vertical fade at both ends. Fade the strands in 3.65–4.35s as the violet fill fades out. Shift the hue from violet 258° to a spectrum from 262° down to -38° over 4.35–5.6s (saturation 94%, lightness 55%). Over 4.4–6.4s travel each strand sideways with a parallax offset of (depth − 0.9) × 0.9 stem widths, wrapped, and spread them 30%; shimmer opacity with a sine per strand; add 28 light streaks, 2–5.5px wide and 220–740px long, moving 1200–4000px/s, from 4.6–5.2s to 6.2–6.8s. Never let strands add up to white: paint a narrow additive glow (2.2x width, 16% opacity) first, then paint every strand opaque in normal compositing so a strand on top hides the one below, then a thin core of 16% of the strand width on peaking strands. Keep 40–50% of the frame dark between strands. Lock into a colour bar over 6.4–7.0s (power3.inOut): 64 contiguous bars of about 31px in spectrum order, with a 28% white flash at 6.95–7.4s. Pull back 7.0–7.85s from 16.4x to 0.54x (power4.out on the logarithm of the zoom) so the K centre lands at x=718px; arm and leg carry the same spectrum strips. Cool the spectrum to the violet folded K over 7.55–8.05s. Lockup: wordmark Kite in Inter 800 at 232px, left at x=901px, fading and sliding 60px in 7.7–8.15s; a 200x6px spectrum rule and the tagline Everything worth watching. at 44px in #bdb7dd at 7.85–8.3s. Hold still 8.3–10.5s apart from one soft sheen over the K at 8.6–9.5s. Finish with 7% grain, a vignette reaching 50% at the edges and a violet bloom behind the mark. Use your own product's mark split into two or three strokes; do not copy any real brand's mark.

## Often confused with

- [3D Ribbon Text Animation](./3d-ribbon-text-animation.md): 3D Ribbon Text uses ribbons as a band that wipes across a title and opens onto a product screen; here the ribbons are the inside of a logo stroke, and the film ends on the logo.
- [Logo Wordmark Reveal](./logo-wordmark-reveal.md): Logo Wordmark Reveal moves a mark into the letters of a name; in this film the mark is entered by the camera, breaks into light strands and is reassembled by a pull-back before the name appears.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/ribbon-intro/hyperframes.json (318 B)
- https://motionboard.app/source/ribbon-intro/index.html (18.8 KB)
- https://motionboard.app/source/ribbon-intro/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "ribbon-intro/hyperframes.json" "https://motionboard.app/source/ribbon-intro/hyperframes.json"
curl -fsSL --create-dirs -o "ribbon-intro/index.html" "https://motionboard.app/source/ribbon-intro/index.html"
curl -fsSL --create-dirs -o "ribbon-intro/package.json" "https://motionboard.app/source/ribbon-intro/package.json"
```

Read `ribbon-intro/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
