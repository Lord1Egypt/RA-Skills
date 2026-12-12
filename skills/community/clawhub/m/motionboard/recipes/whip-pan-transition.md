# Whip Pan Transition

A blush laptop sits on a white seamless with Hello Wren on its screen. It whips out to the left in a horizontal smear while an indigo laptop with a different screen swings in from the right and lands. A second whip brings in a closed graphite lid seen from above, and a third brings in the Wren lockup.

- Position in a launch film: Transitions
- Slug: whip-pan-transition
- Preview video: https://media.motionboard.app/whip-pan.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/whip-pan-transition/
- Film length: 10.6s, 1920x1080
- Original reference: Apple MacBook Neo (YouTube, 0:04) https://www.youtube.com/watch?v=bg3iEHHTGtQ&t=4s
- Original reference: Apple MacBook Neo (YouTube, 0:15) https://www.youtube.com/watch?v=bg3iEHHTGtQ&t=15s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `whip-pan`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The laptop whips out of frame in a blur and a different one swings in
- The camera swings sideways and the next product is already there
- Each device slides past with a motion smear and lands sharp

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.6s. Laptop A sharp 0–3.0s (the Wren line rises 0.45–1.05s, a glare sweeps the screen 1.55–2.5s). Whip 1: A out 3.0–3.32s (0.32s), laptop B in 3.2–3.54s (0.34s) with a 0.3s settle to 3.84s. B holds to 5.3s (glare 4.0–4.95s). Whip 2: B out 5.3–5.62s, the closed lid in 5.5–5.84s with a settle to 6.14s. The lid holds to 7.55s. Whip 3: lid out 7.55–7.87s, lockup in 7.75–8.09s with a settle to 8.39s. The lockup holds 8.4–10.6s (2.2s) |
| Easing | Out: power3.in on x and skew, power2.in on the blur. In: power3.out to the overshoot, then sine.inOut back to 0 over 0.3s; the blur falls with power3.out over 0.44s. The Wren line rises with expo.out, wallpaper pills drift with sine.inOut, the glare uses power2.inOut, the lid roll uses power3.out; all slow drifts are linear (none) |
| Camera | Locked frame; the whip is the subject sliding left across it. Travel ±2800px, skewX −9° at the ends relaxing to 0 on the way in. Motion blur: 7 stacked copies (main plus 6 ghosts, each delayed 5.5ms more, ghost opacity 0.55 − 0.07·i for i = 1–6) and one horizontal Gaussian blur on the group, stdDeviation 0.1 → 56px in x and 0 in y, applied only during a whip. Landing overshoot 26px, then settle to 0. Slow drifts on landed subjects: laptop A scale 1.03 over 0–3.0s, laptop B 1.03 over 3.5–5.35s, the lid 1.03 over 5.85–7.55s |
| Subject | Laptop front view: lid 1100x690px at (410, 120) with a 2px edge and a 10px camera dot, screen 1064x652px with 12px corners, base 1240x34px at (340, 810) with a 320x11px notch and a soft elliptical shadow. A: blush base #f0b4a2, wallpaper of ten 100px-wide pills with 50px radius in magenta, orange and pale pink gradients, text Hello and Wren at 196px weight 800 in near-black. B: indigo base #5470f0, wallpaper of a teal-to-cobalt radial glow with white rings every 60px, text Go and anywhere. at 196px and 188px in white. C: closed lid 1120x720px with 46px corners, graphite #4a4f5a → #1c1e23, a hinge band 46px tall, a 190px W mark embossed at the centre, rotated −5°. Lockup: 190px coral mark, Wren at 190px weight 700, tagline A laptop that keeps up. at 48px |
| Sync | The next subject enters 0.2s after the previous one starts to leave (3.2 vs 3.0s, 5.5 vs 5.3s, 7.75 vs 7.55s), so for about 0.12s both are in motion with white between them. Ghosts of the arriving subject fade out over 0.14s starting 0.1s before the landing, so the landing is sharp. The Wren line has appeared at 1.05s, well before whip 1. The lid roll from −16° to −5° runs with its slide in, 5.5–6.0s. The lockup is still for the last 2.2s |
| Style | Pure white seamless with a floor gradient down to `#eceef1`, a vignette reaching 7% at the edges and static grain at 7% opacity. One accent colour, coral `#ff5a36` (mark gradient #ff7a4d → #ee3f1e), used only on the lockup mark. Inter throughout, wallpaper text 800, wordmark 700, tagline 500 in #646a73; the product is the only subject, no hands |

## Why it works

A viewer reads a whip pan from three things on the same frames: the smear runs only along the direction of travel, the speed peaks as the subject crosses the frame edge, and the next subject arrives from the opposite side in the same direction. Each subject here is seven stacked copies of one layer, the main copy and six ghosts, and every ghost runs the same move 5.5ms later than the one before it. The ghosts trail the leading edge, so the text on the laptop screen stretches into streaks. One horizontal-only Gaussian blur on the group adds the rest, and it is switched off at rest so every landing is sharp. Out uses power3.in, so speed peaks at the edge of the frame; in uses power3.out into a 26px overshoot and a 0.3s settle, which reads as a camera catching its subject. All three whips go right to left, so they read as one camera swinging past three subjects: a blush laptop, an indigo laptop with a different screen, and a closed graphite lid seen from above. The lockup arrives by the same whip, so the ending belongs to the same move. The white seamless hides the cut, each subject holds still for 1.7–3.0s so there is time to read it, and the one accent colour, coral #ff5a36, appears only on the lockup mark.

## Prompt

> Build a 10.6-second, 1920x1080, 30 fps light product film called Whip Pan Transition for a fictional product, Wren (a laptop). Background is pure white with a floor gradient down to #eceef1, a vignette reaching 7% and static grain at 7%; one accent colour coral #ff5a36 used only on the lockup mark; font Inter. Use HTML, CSS and one paused GSAP timeline. Do not use CSS animations or Math.random. There are four subjects, each a full-frame wrapper holding 7 identical copies of its content (the main copy on top and 6 ghosts underneath). A is a laptop in front view: lid 1100x690px at (410, 120), screen 1064x652px, base 1240x34px at (340, 810) in blush #f0b4a2 with a soft elliptical shadow; the screen shows ten pastel-pink, magenta and orange pill columns and the text Hello and Wren at 196px weight 800. B is the same laptop with an indigo base #5470f0 and a cobalt radial wallpaper with white rings and the text Go and anywhere. in white. C is a closed graphite lid seen from above, 1120x720px with 46px corners, a hinge band and a W mark embossed at the centre, rotated −5°. D is the lockup: a 190px coral W mark, Wren at 190px weight 700 and the tagline A laptop that keeps up. at 48px. Place B, C and D at x = +2800px and skewX −9° at time 0. A whip out moves every copy of a subject to x = −2800px and skewX −9° in 0.32s with power3.in; copy i starts 0.0055·i s after the main copy, and ghost i (i = 1–6) is set to opacity 0.55 − 0.07·i when the whip starts. During the whip put a horizontal-only SVG Gaussian blur (feGaussianBlur stdDeviation animated from 0.1 0 to 56 0 with power2.in) on the wrapper through filter: url(#id), and set filter to none when it ends. A whip in moves a subject from x = +2800px to −26px with skewX −9° → 0 in 0.34s with power3.out, then back to 0 over 0.3s with sine.inOut, with the same per-copy delays; its blur falls from 56 to 0.1 with power3.out over 0.44s, and its ghosts fade to 0 over 0.14s starting 0.1s before the main copy lands. Timeline: A is sharp from 0 to 3.0s with Wren rising 40px with expo.out at 0.45s and a white glare band sweeping across the screen 1.55–2.5s with power2.inOut. Whip 1: A out at 3.0s, B in at 3.2s. B holds to 5.3s with a glare at 4.0s. Whip 2: B out at 5.3s, C in at 5.5s while its rotation goes from −16° to −5° over 0.5s with power3.out. C holds to 7.55s. Whip 3: C out at 7.55s, D in at 7.75s. D stays perfectly still from 8.4s to 10.6s. Give landed subjects a linear 1.03x scale drift over their hold. Make the whip the only fast motion, keep every landing sharp and keep each subject still for at least 1.5s.

## Often confused with

- [Match Cut Transition](./match-cut-transition.md): Match Cut Transition keeps one anchor in the same place while the scenes change around it with hard cuts; in Whip Pan Transition every change is a fast sideways move with motion blur and the subject itself leaves and arrives.
- [Foreground Wipe and Flash Transition](./wipe-flash-transition.md): Wipe and Flash Transition covers the change with a sweeping ball and a white flash; in Whip Pan Transition the subject is the thing that swings, smeared along its path, and no extra object covers the cut.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/whip-pan/hyperframes.json (318 B)
- https://motionboard.app/source/whip-pan/index.html (15.1 KB)
- https://motionboard.app/source/whip-pan/package.json (297 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "whip-pan/hyperframes.json" "https://motionboard.app/source/whip-pan/hyperframes.json"
curl -fsSL --create-dirs -o "whip-pan/index.html" "https://motionboard.app/source/whip-pan/index.html"
curl -fsSL --create-dirs -o "whip-pan/package.json" "https://motionboard.app/source/whip-pan/package.json"
```

Read `whip-pan/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
