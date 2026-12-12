# Pixel Transition

Motionboard shot name: Pixel Flip

A white stats card sits on a dark screen with four counting numbers. Square blocks then flip from the top left to the bottom right, turning the dark scene into a saturated blue one with the headline See what to improve next, before the Pylon lockup.

- Position in a launch film: Transitions
- Slug: pixel-transition
- Preview video: https://media.motionboard.app/pixel-flip.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/pixel-transition/
- Film length: 11s, 1920x1080
- Original reference: Webflow Campaigns (YouTube, 1:17) https://www.youtube.com/watch?v=MWbSTVGM-Ws&t=77s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `pixel-flip`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The first scene breaks into square blocks that flip over to the next scene along a diagonal
- A wave of flipping tiles sweeps from the top left and leaves a blue scene behind it
- Half the frame is still the dark card while the other half is already the blue headline

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Card rises 0.1–1.0s; tiles fade up from 0.4s (0.1s stagger, 0.6s each); numbers count 0.5–2.1s (1.3s each, 0.1s offset per tile); card pushes in 0.1–3.7s; pixel flip 3.4–4.67s: the first block starts at 3.4s, the last at about 4.33s, each flip takes 0.34s; headline settles 3.4–5.2s and holds about 1.5s; headline leaves 6.2–6.75s (0.55s); mark at 7.0s (0.8s), wordmark at 7.2s (0.9s), tagline at 7.6s (0.8s); lockup settled at 8.4s and still to the end (2.6s) |
| Easing | Block flip power3.inOut (cubic in-out) on the flip progress; card rise, headline settle and lockup expo.out; tile fade-up power3.out; number counts and glow drift power2.out; headline exit power2.in; card push and the driving proxy tween linear |
| Camera | Locked frame. The only camera-like motion is a slow push on the card, scale 1.0→1.035 over 0.1–3.7s, and the headline's settle from scale 1.08 to 1 over 3.4–5.2s as it is revealed |
| Subject | A 32x18 grid of 60px blocks over the full 1920x1080 frame. Each block's start delay = (column + row) / 48 × 0.85s + a seeded jitter of ±0.04s (mulberry32, seed 93) + 0.04s, so delays run from 0 to about 0.93s. Flip progress f over 0.34s: for f below 0.5 the block shows scene A at width 60 × (1 − 2f), for f from 0.5 it shows scene B at width 60 × (2f − 1), centred in its cell, with a height squeeze of 12% × sin(πf). Scene A: a white card 920x556px, corner radius 30px, title Spring launch 44px, a Delivered chip 28px, four tiles 406x176px (corner radius 20px) with numbers at 64px weight 700 (48,210 sent, 61% opened, 9.4% clicked, 1,312 sign-ups), labels 30px and an 8px bar under each. Scene B: headline See what to / improve next. at 124px on 134px lines. Lockup: mark 160px, wordmark Pylon 160px, tagline 50px |
| Sync | Numbers settle at 2.1s, 1.3s before the first block flips at 3.4s; the card's own blocks begin flipping around 3.6s, so the figures can still be read as the sweep starts at the corner; the headline is already inside scene B's layer, so it appears block by block as the front passes and finishes settling at 5.2s; the headline leaves at 6.75s and the mark starts 0.25s later at 7.0s, so the two never share the frame |
| Style | Scene A `#09090b` with two faint glows (blue `rgba(58,76,255,0.20)`, violet `rgba(150,90,255,0.12)`), white card, tiles `#f3f4f8`, one accent blue `#2a3cff` for the bars; scene B a 135° gradient `#2a3cff`, `#4650ff`, `#6a5cff` with a lavender glow and a deep-blue glow; gap colour `#101a9c`; Inter, headline and wordmark weight 700 at −0.04em tracking, tabular figures for the counts; vignette reaching 22% black at the edges; no grain |

## Why it works

The two scenes share nothing, so the eye can tell them apart on any frame: a small white card on near-black against one large white headline on saturated blue. The grid makes the cut something to watch. 60px blocks are large enough to read as squares at 1920x1080, and 576 of them give a front you can follow across the frame. The sweep runs on a 45° line from the top left to the bottom right, so a mid-sweep frame shows scene B behind the front, scene A ahead of it and a band of half-turned blocks between them, and the move reads in a contact sheet. About 37% of the diagonal is in flight at once, which keeps the band narrow enough to read as an edge. Each block is a flip (it narrows to nothing at its midpoint and widens again showing the other scene), and the colour changes exactly at the midpoint, so there is no cross-fade anywhere. A seeded jitter of ±0.04s breaks the ruler line into pixels. The gaps of narrowing blocks show a deep blue, #101a9c, which marks the front. The numbers on the card finish counting 1.3s before the sweep starts, so scene A is read before it is taken apart, and the headline already sits in its layer, so every block that lands shows real scene B pixels. The headline holds about 1.5s before the lockup begins on the same blue.

## Prompt

> Build an 11-second, 1920x1080, 30 fps product film called Pixel Flip for a fictional product, Pylon (an email campaign tool). Font Inter. Scene A is dark, #09090b, with two faint glows (blue rgba(58,76,255,0.20) and violet rgba(150,90,255,0.12)); scene B is saturated blue, a 135° gradient #2a3cff, #4650ff, #6a5cff with a lavender glow at the top right and a deep-blue glow at the bottom left. Scene A holds a centred white stats card, 920x556px with 30px corners and a large soft shadow: the title Spring launch (44px, weight 700) and a green Delivered chip (28px) in the header, then four tiles in a 2x2 grid (each 406x176px, corners 20px, fill #f3f4f8): 48,210 sent, 61% opened, 9.4% clicked, 1,312 sign-ups, with the number at 64px weight 700 in tabular figures, the label at 30px and an 8px bar in #2a3cff under each that fills to its share (100%, 61%, 9.4%, 2.7%). A small Pylon mark and name sit at the top left. The card rises 46px from scale 0.96 over 0.1–1.0s (expo.out), the tiles fade up with a 0.1s stagger from 0.4s, the numbers count from 0 over 1.3s each (power2.out, from 0.5s with a 0.1s offset per tile) and the card pushes in from 1.0 to 1.035 until 3.7s, so every figure is settled and readable from 2.1s. The transition runs 3.4–4.67s on a 32x18 grid of 60px blocks. Keep two full-frame layers, scene A on top and scene B below, and clip each layer every frame with clip-path: path() built from the block states in one render(t) function driven by a single linear proxy tween over the whole timeline. Each block has a start delay = (column + row) / 48 × 0.85s + a seeded jitter of ±0.04s (mulberry32, seed 93) + 0.04s, so the sweep runs on a 45° front from the top left to the bottom right, and it flips over 0.34s with progress f eased by power3.inOut: for f below 0.5 the block shows scene A at width 60 × (1 − 2f), from 0.5 it shows scene B at width 60 × (2f − 1), centred in its cell, with a height squeeze of 12% × sin(πf). Merge neighbouring finished blocks of a row into one rectangle. Set the root background to #101a9c so the gaps of narrowing blocks mark the front. Scene B carries the headline See what to / improve next. at 124px on 134px lines, weight 700, −0.04em tracking, centred on two lines; it sits in the layer before the blocks reveal it and settles from scale 1.08 to 1 over 3.4–5.2s (expo.out) while the two glows drift for 4.6s (power2.out). Hold the headline about 1.5s, then it leaves 6.2–6.75s (fade, 36px up, 10px blur, power2.in). Lockup on the blue: a white 160px mark made of three stacked slabs forming a tower scales 0.6→1 at 7.0s (0.8s, expo.out), the wordmark Pylon at 160px slides in from 40px left at 7.2s (0.9s, expo.out), the tagline Campaigns that learn. at 50px rises 18px at 7.6s (0.8s, expo.out); everything is settled by 8.4s and still to 11s. Add a vignette (transparent to 22% black from a 58% radius) and no grain. Use only deterministic timeline tweens and the one render(t); no CSS animations.

## Often confused with

- [Dither Effect](./dither-effect.md): Dither Reveal turns two images into coarse dots and back, a look applied to one picture; Pixel Transition keeps both scenes sharp and cuts between them as square blocks flip along a diagonal.
- [Foreground Wipe and Flash Transition](./wipe-flash-transition.md): Foreground Wipe & Flash covers the frame with a soft object or a glow and swaps scenes behind it; here hard-edged square blocks flip along a diagonal, so the front stays visible for the whole cut.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/pixel-flip/hyperframes.json (318 B)
- https://motionboard.app/source/pixel-flip/index.html (12.8 KB)
- https://motionboard.app/source/pixel-flip/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "pixel-flip/hyperframes.json" "https://motionboard.app/source/pixel-flip/hyperframes.json"
curl -fsSL --create-dirs -o "pixel-flip/index.html" "https://motionboard.app/source/pixel-flip/index.html"
curl -fsSL --create-dirs -o "pixel-flip/package.json" "https://motionboard.app/source/pixel-flip/package.json"
```

Read `pixel-flip/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
