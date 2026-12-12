# Checkmark Animation

Motionboard shot name: Setup Complete Check

A TV setup screen titled Setting up Halo shows a streaming box icon with pulse rings and the line Connecting to Living Room…. The icon turns into a large green circle, a check draws in, one ring pulses out and the line changes to You're all set, before the Halo lockup.

- Position in a launch film: Ending
- Slug: checkmark-animation
- Preview video: https://media.motionboard.app/success-check.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/checkmark-animation/
- Film length: 11s, 1920x1080
- Original reference: Apple TV 4K (YouTube, 1:08) https://www.youtube.com/watch?v=bNdmGYamiWM&t=68s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `success-check`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A pairing screen with pulse rings turns into a green circle with a check
- The check draws itself and one ring pulses out of the circle
- Setup ends on a big You're all set

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Screen fades in 0–0.7s; device icon pops in 0.3–1.0s; status line Connecting to Living Room… fades in 0.55–1.05s; four pulse rings start at 0.5, 1.0, 1.5 and 2.0s and each grows for 1.8s; rings fade out 2.9–3.2s; icon cross-fades to the green circle 3.0–3.3s; squash 3.3–3.84s; check strokes in 3.5–3.85s; one ring pulses out 3.62–4.52s; You're all set rises 3.5–4.1s and the sub-line 3.75–4.35s; steps complete 3.1–4.1s; hold to 6.4s; screen clears 6.4–7.0s; lockup builds 7.0–8.2s and holds still to 11s |
| Easing | Screen fade-in and sub-line fades power2.out; icon pop, status rise and lockup rises expo.out; rings grow with power1.out and fade with power1.in; icon beat power2.out then power2.inOut; green circle scales in with power3.out, then squashes with power2.in to 0.92, power2.out to 1.04 and power2.inOut back to 1; check stroke power2.out; the one-off ring grows with power2.out and fades with power1.in; screen clear power2.in; glass sheen power1.inOut |
| Camera | Locked camera. The only scale on the screen is a 1.02 → 1 settle over 0.7s at the start and a 1 → 0.97 shrink while it clears at 6.4–7.0s |
| Subject | TV screen 1760x960px at (80, 60) with 34px corners and a 14px near-black bezel; title Setting up Halo at 56px, weight 600; a Home-5G chip and a SETUP label in the top corners at 28px; device icon a 220px white circle holding a streaming box glyph with a blinking green LED; four rings of 220px with a 5px green stroke, growing to 2.1x; green circle 280px with a white check drawn with a 22px stroke and round caps; status Connecting to Living Room… at 36px, then You're all set at 76px, weight 800, and Living Room is ready to stream. at 36px; step row Network, Pairing, Finish with 38px dots and 30px labels; lockup mark 176px, wordmark Halo at 188px weight 800, tagline Plug in. Press play. at 56px |
| Sync | The icon fades out as the green circle fades in on the same frame (3.0s); the check starts at 3.5s while the circle rebounds from 0.92 to 1.04; the ring pulses out at 3.62s when the circle peaks at 1.04; You're all set arrives 0.5s after the circle lands, with the Pairing and Finish steps turning green around it; while connecting, a ring starts every 0.5s and the icon gives a 1.045 beat 0.45s after each one |
| Style | Paper background `#eceef1` with a soft radial wash and a 10% edge vignette; screen gradient `#fbfcfd` to `#f0f3f7`; one accent green `#1fcf5a` (circle gradient `#3be57a` to `#12b04a`); ink `#101522`, grey text `#4a5163` and `#868da0`; Inter throughout; a faint diagonal sheen on the glass at 35% opacity; no grain |

## Why it works

A device icon with pulse rings reads as a connection in progress, and a solid green circle with a check reads as the end of it, so the whole story fits in one centred object. The cross-fade happens on one frame at 3.0s and the circle lands at the same position and about the same size, so the eye stays on the same spot. The squash 1 → 0.92 → 1.04 → 1 gives the circle weight, and the check starts drawing at 3.5s while the circle is still rebounding, so the stroke seems to push it back to rest. One ring pulses out at 3.62s as the circle peaks, which marks the moment without confetti. The status line changes with the picture: a 36px grey line while connecting, then a 76px bold You're all set, so the result is readable from across a room. The step row at the bottom confirms the same result in a second place. Everything sits on a locked frame inside a TV bezel, so the only motion is the object and the text. There is one accent colour, green #1fcf5a.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Checkmark Animation for a fictional product, Halo (a streaming box). Background paper #eceef1, one accent green #1fcf5a (gradient #3be57a to #12b04a), ink #101522, font Inter. Draw a TV setup screen: a 1760x960px rounded rectangle (34px corners, gradient #fbfcfd to #f0f3f7) at (80, 60) with a 14px #15181e bezel and a soft shadow; the title Setting up Halo at 56px, weight 600, in #868da0 at the top; a Home-5G chip and a SETUP label in the two top corners at 28px; and a step row near the bottom (Network done, Pairing active, Finish pending: 38px dots, 30px labels, 110px connectors). At the centre (960, 480) put a 220px white circle holding a streaming box glyph with a green LED, and four 220px rings with a 5px green stroke behind it. Beat 1, 0.5–3.0s: start a ring every 0.5s (0.5, 1.0, 1.5, 2.0s), each scaling to 2.1x over 1.8s with power1.out while its opacity goes 0.5 → 0 with power1.in, and give the icon a 1.045 beat 0.45s after each ring starts. Show the status line Connecting to Living Room… at 36px. Beat 2 at 3.0s: fade the rings, fade the icon out over 0.22s while a 280px green circle fades in and scales 0.786 → 1 (0.3s, power3.out), then squash 1 → 0.92 (0.14s, power2.in) → 1.04 (0.18s, power2.out) → 1 (0.22s, power2.inOut). Hide the check in CSS (opacity 0) and set it visible at 3.5s; it is an SVG path with pathLength 100, dasharray 100, white, 22px stroke, round caps, and stroke-dashoffset 100 → 0 over 0.35s with power2.out. At 3.62s one 280px ring with a 7px green stroke starts at opacity 0.6 and scales to 1.9x while fading to 0 over 0.9s. Swap the status: Connecting fades out at 3.0s, then You're all set rises in at 3.5–4.1s at 76px, weight 800 (expo.out, 18px up), then Living Room is ready to stream. at 36px at 3.75–4.35s. Fill the Pairing step at 3.1s and the Finish step at 3.9s. Hold until 6.4s, then fade the screen out and scale it to 0.97 over 0.6s (power2.in). Lockup at 7.0–8.2s: a 176px green rounded-square mark (a white ring with a gap and a centre dot) scales 0.82 → 1 with expo.out while an echo outline expands to 1.8x; the wordmark Halo at 188px, weight 800, slides in from 60px left at 7.15s; the tagline Plug in. Press play. at 56px rises at 7.5s. Everything holds still from 8.2s to 11s. Drive it all from one paused GSAP timeline, set hidden start states in CSS, and use no CSS animations, no random values and no film grain.

## Often confused with

- [Confetti Success Animation](./confetti-success-animation.md): Confirmation Burst shows a tap and a payment seal with flying fragments over a phone; Checkmark Animation is one centred object that goes from connecting to done, with a stroke-drawn check and a single ring.
- [Ripple Effect](./ripple-effect.md): Ripple Effect sends rings out from a headline to reveal the product; in Checkmark Animation the rings mean a connection in progress and then one ring marks the result.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/success-check/hyperframes.json (318 B)
- https://motionboard.app/source/success-check/index.html (15.7 KB)
- https://motionboard.app/source/success-check/package.json (302 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "success-check/hyperframes.json" "https://motionboard.app/source/success-check/hyperframes.json"
curl -fsSL --create-dirs -o "success-check/index.html" "https://motionboard.app/source/success-check/index.html"
curl -fsSL --create-dirs -o "success-check/package.json" "https://motionboard.app/source/success-check/package.json"
```

Read `success-check/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
