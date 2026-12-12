# Aurora Background

Motionboard shot name: Aurora Words

A full-frame pink, violet and blue aurora drifts on a near-black background while the words Build, your, next, idea and with cut in one at a time, each in white at 250px. The word Bloom arrives with the aurora at its brightest and clears, and then a flower mark, the wordmark and a tagline settle over the calmer aurora.

- Position in a launch film: Opening
- Slug: aurora-background
- Preview video: https://media.motionboard.app/aurora-words.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/aurora-background/
- Film length: 10s, 1920x1080
- Original reference: Lovable (YouTube, 0:00) https://www.youtube.com/watch?v=EOxxULOG8SI

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `aurora-words`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Soft pink and violet colour fields flowing behind one big white word at a time
- Words flashing on the beat over a moving gradient background
- The last word makes the background glow brighter, then the logo appears

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.0s. Aurora fades up 0–1.5s. Words cut every 0.7s: Build 0–0.7s, your 0.7–1.4s, next 1.4–2.1s, idea 2.1–2.8s, with 2.8–3.5s; Bloom 3.5–5.6s with its letters rising 3.5–4.45s; aurora brightens 3.4–4.4s and relaxes 5.3–7.0s; Bloom clears 5.25–5.55s; flower mark blooms 5.65–6.75s, wordmark 5.9–6.95s, tagline 6.5–7.3s; lockup holds still to 10.0s (about 2.7s) |
| Easing | Aurora fade-in uses a cubic ease-out over 1.5s; the brightening and its relaxation use smoothstep; word entry blur and scale use power2.out in 0.18s; the drift on each word is linear (none); Bloom letters, wordmark letters, mark rotation and tagline use expo.out; mark petals use back.out(1.7); Bloom exit uses power2.in in 0.3s; the beat pulse decays as exp(−t/0.12s) |
| Camera | Locked, no camera move. Each word is centred and pushes in 4% over its 0.7s (scale 1 → 1.04, linear); Bloom pushes in 6% over 1.85s |
| Subject | Words in Inter 800 at 250px, letter-spacing −0.045em, white; Bloom at 300px with a soft pink glow behind it; 4 ribbons of 19 blots (radius 170–270px, stretched 1.4–1.6x horizontally) and 3 edge blobs (radius 380–470px) on a 1920x1080 canvas; dark scrim ellipse 1050x430px at 50% 50%; lockup with a 190px six-petal flower mark, Bloom wordmark at 184px weight 700, and the tagline From idea to working app in minutes. at 38px |
| Sync | Every cut triggers a brightness pulse in the aurora; the aurora starts brightening 0.1s before Bloom appears, so the colour change arrives with the brand word; Bloom has fully cleared at 5.55s, 0.05s before the lockup layer starts at 5.6s; the mark petals open before the wordmark letters so the mark reads first |
| Style | Background `#05050b`, aurora colours pink `#ff3fa0`, violet `#7c4dff`, blue `#3a6bff` and a little orange `#ff8a3a`, hot variants `#ff5cc4`, `#9e68ff`, `#38b0ff`, `#ffc448` at the brand word; white type; Inter throughout; vignette reaching 45% at the edges and grain at 32% overlay re-rolled every 1/24s |

## Why it works

The aurora is the only thing that never stops moving, so the film feels alive while the words change by hard cut. Four ribbons and three edge blobs drift on slow sine curves, each blot a soft gradient with a bright core and a blue halo, so colours blend into each other without turning grey. The middle of the frame stays darker (a dark scrim sits behind the words), which keeps the white type readable on every frame. Every cut adds a short brightness kick that fades in about 0.12s, so the background pulses on the beat of the words. The brand word gets the film's one real change: the aurora brightens, swells and shifts to hotter colours (pink lighter, violet lighter, blue toward cyan, orange toward gold) while the letters of Bloom rise in. Before the lockup the word clears first, then the flower mark, wordmark and tagline settle over a calmer aurora. The first frame is a white word on black, and the aurora fades up behind it, as in the Lovable original. One accent, pink #ff3fa0.

## Prompt

> Build a 10-second, 1920x1080, 30 fps dark launch film called Aurora Background for a fictional product, Bloom (an app builder). Background #05050b, font Inter, white type, accent pink #ff3fa0. Draw a full-frame aurora on a 1920x1080 canvas 2D, redrawn from timeline time in one onUpdate (no CSS animation, no Math.random). Use source-over only, never additive blending. Make 4 ribbons: each has a centreline y = y0 + a1·sin(2π·f1·s + p1 + w1·t) + a2·sin(2π·f2·s + p2 + w2·t) for s from 0 to 1 across x −280..2200, with 19 soft blots along it (radius 170–270px, stretched 1.4–1.6x horizontally, radius varying along the ribbon). Each blot is a radial gradient: core colour at alpha a, 0.28 at 0.8a, 0.6 at 0.28a in a halo mixed 55% toward blue, 1.0 at 0. Ribbon colours run orange #ff8a3a → pink #ff3fa0 → violet #7c4dff at the top, blue #3a6bff → violet → pink at the bottom, plus a mid ribbon and a thin ribbon at lower alpha. Add 3 edge blobs of radius 380–470px at the right, left and top right, drifting on slow sine curves. Put a dark scrim (ellipse 1050x430px, rgba(5,5,11,0.5) fading to 0) behind the words. The aurora fades in over 0–1.5s with a cubic ease-out. Show one word per hard cut, Inter 800, 250px, letter-spacing −0.045em, centred: Build 0–0.7s, your 0.7–1.4s, next 1.4–2.1s, idea 2.1–2.8s, with 2.8–3.5s. The first word is sharp on frame 0; later words enter with an 18px blur and scale 1.1 settling in 0.18s (power2.out), and each word pushes in 4% linearly over its 0.7s. On every cut add an aurora brightness pulse that decays as exp(−t/0.12s). The brand word Bloom runs 3.5–5.6s at 300px with a soft pink glow: its letters rise 46px from a 14px blur with a 0.05s stagger (0.75s, expo.out), it pushes in 6% over 1.85s, and it clears 5.25–5.55s (opacity to 0 and 14px blur, power2.in). During 3.4–4.4s the aurora brightens with smoothstep: alpha gain from 0.85 to 1.35, radii +20%, ribbons pulled 16% toward the vertical centre and colours mixed 80% to hot variants (#ff5cc4, #9e68ff, #38b0ff, #ffc448); relax to 35% of that over 5.3–7.0s. Lockup from 5.6s: a 190px six-petal flower mark (3 petals violet-pink, 3 orange-pink, white centre) rotates in from −40° and scales 0.7→1 over 0.9s (expo.out) while the petals open with back.out(1.7), stagger 0.06s, from 5.65s; the wordmark Bloom at 184px weight 700 rises letter by letter from 5.9s (0.85s, expo.out, stagger 0.05s); the tagline From idea to working app in minutes. at 38px rises at 6.5s. Hold the lockup still to 10.0s. Finish with a vignette reaching 45% at the edges and 32% overlay grain re-rolled every 1/24s from a seeded generator.

## Often confused with

- [One Word per Cut](./one-word-per-cut.md): One Word per Cut cuts between full-frame backgrounds that change on every word; in Aurora Background one moving aurora stays behind all the words and only brightens at the brand word.
- [Light Leak Transition](./light-leak-transition.md): Light Leak Transition is a warm light flash that covers a cut on a photographic scene; Aurora Background is a continuous coloured gradient field behind text and never covers the picture.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/aurora-words/hyperframes.json (318 B)
- https://motionboard.app/source/aurora-words/index.html (14.2 KB)
- https://motionboard.app/source/aurora-words/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "aurora-words/hyperframes.json" "https://motionboard.app/source/aurora-words/hyperframes.json"
curl -fsSL --create-dirs -o "aurora-words/index.html" "https://motionboard.app/source/aurora-words/index.html"
curl -fsSL --create-dirs -o "aurora-words/package.json" "https://motionboard.app/source/aurora-words/package.json"
```

Read `aurora-words/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
