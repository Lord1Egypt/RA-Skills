# Crash Zoom

Motionboard shot name: Crash Zoom Landing

A wide frame shows a laptop running a build with the line UP TO 18× FASTER BUILDS below it. The camera punches into the 18× in 0.4s and lands sharp with a shake on a 450px number and 41m 02s → 2m 17s, punches through it onto FASTER BUILDS, then crashes back out to the laptop, now showing Passed, before the Torrent lockup.

- Position in a launch film: Product reveal
- Slug: crash-zoom
- Preview video: https://media.motionboard.app/crash-zoom.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/crash-zoom/
- Film length: 10.5s, 1920x1080
- Original reference: Apple MacBook Pro M6 (YouTube, 0:19) https://www.youtube.com/watch?v=xWfNhWn88Bc&t=19s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `crash-zoom`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The frame punches in on the number in a few frames and lands sharp with a shake
- The camera smashes through the number and arrives on the next words
- A fast zoom with a streaked blur, then it snaps back out to the wide shot

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.5s. Laptop rises 0.1–1.1s; stat line appears 0.55–1.65s; six pipeline stages fill 0.8–2.35s; crash 1 2.50–2.90s (0.40s, arrival at 2.77s) and a hold on 18× to 3.95s (1.2s); crash 2 3.95–4.35s (arrival at 4.22s) and a hold on FASTER BUILDS to 5.50s (1.3s); crash 3, the crash out, 5.50–5.90s (arrival at 5.77s); the wide frame holds to 7.1s and fades 7.1–7.5s; lockup 7.25–8.3s, then still to the end (2.2s) |
| Easing | Each crash is one progress value u from 0 to 1 over 0.40s: power4.inOut over the first 68% (0.27s) up to 104.5% of the move, then a smoothstep back to 100% over the last 32% (0.13s). Trailing copy k uses the same curve at u − k × 0.055, so the copies trail the main layer and merge at the landing. Fades inside a move use smoothstep; text fade-ins after a landing use power2.out (0.45–0.5s); the laptop rise, stat line and lockup use expo.out; the wide-frame drift is sine.inOut; the shake is linear, one frame per step |
| Camera | Locked camera with three zoom cuts. Crash 1: the wide layer scales 1→3 about the 18×, and the 450px land layer scales 0.333→1 from the position of the 18×, so both share one path; the wide layer fades out over 45–90% of the move and the land layer fades in over 0–35%. Crash 2: land 1 scales 1→3.6 and fades over 30–80% while the words scale 0.38→1 and fade in over 5–45%. Crash 3: the words scale 1→0.36 and fade over 0–60% with trailing copies; the wide frame scales 1.6→1 underneath with no copies and fades in over 20–80%. Blur: seven copies at opacity 0.50 falling to 0.07, multiplied by sin of the first 78% of the move, plus a CSS blur peaking at 16px (18px on land 1 in crash 2). Shake after each landing: five 1/30s steps at (−18, 11) −0.4°, (14, −9) 0.32°, (−8, 6) −0.16°, (3, −2) 0.05°, then (0, 0) |
| Subject | A silver-grey laptop drawn in CSS at full size: lid 1280x730px, screen 1244x694px, base 1450px wide (75% of the frame width), lid top at y 30px. All text on the screen is 26px or larger. The screen shows a Torrent build pipeline in six rows 84px apart (stage name 30px, sub-line 26px, time 30px, and the progress bar on its own line under the sub-line, so it never crosses text): Checkout 4s, Install 18s, Lint & types 9s, Test 52s, Build 38s, Deploy preview 16s. Beside them, a status chip (Running, later Passed, 26px) and a Build time card with an 84px figure and a bar chart of eight builds, seven grey and the newest in the accent. Stat line under the laptop (top at y 850px): UP TO (40px, letter spacing 0.2em), 18× (150px, Inter 800) and FASTER BUILDS (96px, Inter 800), 34px apart. Land 1: UP TO 46px, 18× 450px, 41m 02s → 2m 17s at 64px and a 30px caption. Land 2: FASTER and BUILDS at 300px on two 258px lines, BUILDS in the accent with a soft glow, and a 36px line below |
| Sync | Each landing and its shake start on the same frame (2.77s, 4.22s, 5.77s). After landing 1 the glow starts at 2.62s, then UP TO at 2.95s, the 41m 02s → 2m 17s line at 3.08s and the caption at 3.22s, so the number is read first and its proof second. The status chip, the build-time number and the last stage change while the wide frame is hidden (4.5–4.7s), so the second visit shows the finished build: Passed, 2m 17s, ↓ 94%. 41m 02s divided by 2m 17s is 18, the number in the stat line |
| Style | Background `#09090b`, one accent cyan `#38d4ff`, Inter throughout (weights 600–800); the number and the words use a white gradient (18× from white to #a6ebff, words from white to #9a9aa6); a soft cyan glow behind each landing and behind the laptop; grain at 7% opacity and a vignette reaching 60% at the edges |

## Why it works

The move has three parts and all three have to be on screen: speed, blur and a hard landing. Each crash lasts 0.40s and is split at 68%: the first 0.27s is a power4.inOut punch that reaches 104.5% of the target, and the last 0.13s settles back to 100%, so the frame arrives with a small overshoot. The blur is built from seven trailing copies of the layer, each lagging the main layer by 0.055 of the move, plus a CSS blur that peaks mid-move, so the streak follows the real path of the zoom and collapses to a sharp frame the moment the motion stops. A 5-frame camera shake starts on the arrival frame and sells the impact. Each zoom lands on something the eye is already reading: the 18× in the stat line scales ×3 from its own position and a 450px copy takes over on the same path, so there is no jump. Every landing holds 1.2–1.3s so the number and the words can be read. The wide frame is calm on purpose, with a slow 3% drift and a build filling, because the first punch only reads against stillness. The crash out blurs one zoom: only the words get trailing copies and the wide frame blurs in underneath. One accent, cyan #38d4ff, on a near-black frame.

## Prompt

> Build a 10.5-second, 1920x1080, 30 fps dark product film called Crash Zoom Landing for a fictional product, Torrent (a build and CI tool). Background #09090b, one accent color cyan #38d4ff, font Inter (weights 600–800). The film has three full-frame layers on one GSAP timeline: a wide frame W, a land layer L1 and a land layer L2. W is a CSS laptop (lid 1280x730px at y 30px, screen 1244x694px, base 1450x28px, drawn at full size so it fills 75% of the frame width, with all screen text 26px or larger) showing a Torrent pipeline in six rows 84px apart (name 30px, sub-line 26px, time 30px, the progress bar on its own line under the sub-line so it never crosses text): Checkout 4s, Install 18s, Lint & types 9s, Test 52s, Build 38s, Deploy preview 16s, whose bars fill from 0.8 to 2.35s, plus a Running chip and a Build time card with an 84px figure and a bar chart. Under the laptop (top at y 850px) sits the stat line UP TO (40px) 18× (150px, Inter 800) FASTER BUILDS (96px). L1 holds UP TO (46px), 18× at 450px, 41m 02s → 2m 17s at 64px and a 30px caption. L2 holds FASTER and BUILDS at 300px on two lines, BUILDS in the accent, and a 36px line under them.
>
> Zoom blur: give every layer seven trailing copies (clone the layer's innerHTML into seven absolutely positioned divs behind it and re-copy on each update). Drive each crash with one proxy tween whose progress u goes 0 to 1 over 0.40s with ease none and whose onUpdate computes everything: e(u) = 1.045 × power4.inOut(u / 0.68) for u < 0.68, then 1.045 settling to 1 with a smoothstep over the rest. A layer's transform is translate(x, y) scale(s) about the frame centre, interpolated by e between its start and end pose. Copy k (1 to 7) uses e(u − k × 0.055), so the copies trail the main layer and merge when the motion stops. Copy opacity is 0.5 × (1 − (k − 1) / 7) × sin(π × min(u / 0.78, 1)). Add a CSS blur on the layer of 16px × sin(...)^1.2 and switch the filter off below 0.2px.
>
> Crashes: crash 1 at 2.50s, W scales 1 → 3 about the 18× while L1 scales 1/3 → 1 from the position of the 18×; W fades out over 45–90% of the move and L1 fades in over 0–35%. Crash 2 at 3.95s, L1 scales 1 → 3.6 and fades over 30–80% while L2 scales 0.38 → 1 and fades in over 5–45%. Crash 3 at 5.50s (the crash out), L2 scales 1 → 0.36 with copies and fades over 0–60%, and W scales 1.6 → 1 underneath with its own 14px blur and no copies, fading in over 20–80%. After each arrival (68% of the move) shake the layers in five 1/30s linear steps: (−18, 11) −0.4°, (14, −9) 0.32°, (−8, 6) −0.16°, (3, −2) 0.05°, (0, 0). Hold each landing 1.2s or more. Switch the chip to Passed and the number to 2m 17s while W is hidden (4.5–4.7s). From 7.1s fade W out and build the lockup: three cyan chevrons, Torrent (150px, Inter 700) and Builds that land before you blink. (38px), settled by 8.3s and still to the end. Add 7% grain and a vignette. Use no CSS animations, no random and no Date; every value comes from the timeline.

## Often confused with

- [Dolly Zoom Effect](./dolly-zoom-effect.md): Dolly Zoom backs the camera away while the lens zooms in, so the subject keeps its size and the space behind it changes shape; Crash Zoom changes the framing itself in 0.40s, with trailing blur copies and a shake, and lands on a new subject.
- [Zoom-to-Cursor Effect](./zoom-to-cursor.md): Zoom to Cursor pushes to a UI element in 0.4–0.8s and holds for a click or an input before pulling back; Crash Zoom punches through numbers and words with a streaked blur and a camera shake, and each landing is a new layer.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/crash-zoom/hyperframes.json (318 B)
- https://motionboard.app/source/crash-zoom/index.html (24.4 KB)
- https://motionboard.app/source/crash-zoom/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "crash-zoom/hyperframes.json" "https://motionboard.app/source/crash-zoom/hyperframes.json"
curl -fsSL --create-dirs -o "crash-zoom/index.html" "https://motionboard.app/source/crash-zoom/index.html"
curl -fsSL --create-dirs -o "crash-zoom/package.json" "https://motionboard.app/source/crash-zoom/package.json"
```

Read `crash-zoom/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
