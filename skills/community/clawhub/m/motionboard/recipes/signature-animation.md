# Signature Animation

Motionboard shot name: Script Write-on

A handwritten hello writes itself in white over a warm, softly blurred room, stroke by stroke, with a faint shadow under the pen line. A sans line fades up under it, the footage darkens, and the word moves up above the Wren lockup.

- Position in a launch film: Opening
- Slug: signature-animation
- Preview video: https://media.motionboard.app/script-write.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/signature-animation/
- Film length: 11s, 1920x1080
- Original reference: Dia (YouTube, 0:00) https://www.youtube.com/watch?v=4KSEnh5GUDA

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `script-write`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A handwritten word writes itself stroke by stroke over soft warm footage
- The pen slows on the loops and speeds up on the straight strokes
- The script shrinks and moves up to sit above the logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. The plate pushes in 0–11s. The word writes 0.4–3.75s in five segments: h 0.4s (0.9s), h arch and e 1.3s (0.8s), first l 2.1s (0.48s), connector and second l 2.58s (0.62s), o and tail 3.2s (0.55s). The sans line rises at 4.0s (0.8s) and clears at 6.5s (0.4s). The plate darkens 6.0–7.2s. The script moves up and shrinks 6.6–7.6s. The mark lands at 7.3s (0.7s), the wordmark at 7.45s (0.7s), the tagline at 7.9s (0.55s). The lockup is settled at 8.45s and holds to the end (2.55s) |
| Easing | Pen segments power1.out for the h, first l and o, sine.out for the h arch with the e and for the connector with the second l, so every segment moves from its first frame; sans line power3.out in and power2.in out; plate darkening power2.inOut; script move power3.inOut; mark and wordmark `cubic-bezier(0.16,1,0.3,1)` (expo.out); mark W stroke power2.inOut; tagline power3.out; plate push-in linear; bokeh sine.inOut |
| Camera | No camera move on the type. The footage plate pushes in from 1.0x to 1.04x over 0–11s, linear, around the frame centre, in its own layer; the script, the sans line and the lockup sit above it and do not scale with it. Each of 12 bokeh discs drifts up to 50px sideways and 40px up or down over the whole film |
| Subject | One SVG path in a 760x400px box at left 580px and top 230px, stroke #fffaf0, 20px wide, round caps and joins, under a `drop-shadow(0 8px 12px rgba(40,14,0,0.5))`. The word spans about 710px. Baseline y=300, e and o top y=192 (x-height about 108px), h and both l tops y=36 with loops about 55px apart. The o is a closed oval as tall as the e and about 1.1x its width, joined from the second l by a low connector and ended with a short flat flick to the right; nothing after the second l rises above the top of the e. Each segment is drawn with pathLength 1, dasharray 1 2 and dashoffset 1.01 to 0, and stays at opacity 0 until its own draw starts. Plate: sky gradient, a blurred window glow with three dark bars, a dark shelf, a lamp glow, a dark table band and plant shapes in one group with a 16px blur, plus 12 bokeh discs of 70–220px. After the word, the script wrapper moves up 60px and scales to 0.8 |
| Sync | Each segment starts on the frame where the previous one ends its draw window (0.4, 1.3, 2.1, 2.58, 3.2s), so the pen never lifts; the sans line rises 0.25s after the last stroke lands (3.75s to 4.0s) and stays fully readable 4.8–6.5s; the plate starts to darken at 6.0s before the sans line clears at 6.5s, and the script move at 6.6s hands the frame to the lockup; the mark starts at 7.3s while the script is still settling, and the wordmark starts when the mark W starts to draw (7.45s) |
| Style | Warm footage look: sky orange and deep brown plate under a 20% dark overlay (52% for the lockup) and a vignette to rgba(20,8,2,0.5), no grain; white script `#fffaf0`; one accent amber `#ff9a3c`; Inter 600 64px sans line with letter-spacing -0.015em; wordmark Inter 700 128px with letter-spacing -0.04em; tagline Inter 500 44px; mark 130px, a cream `#fff8ee` rounded square with a dark brown `#3a1c0e` W |

## Why it works

The word is one hand-drawn SVG path drawn with stroke-dashoffset, never a font outline, so the pen has a real centre line to follow: it climbs into the h, loops at the top of the h and both l, and joins every letter to the next without lifting. A font outline has no such line, and tracing it would draw each letter's edge twice. The path is split into five segments at natural pen points and each segment has its own duration and ease, so the pen slows on the loops and runs fast on the straight strokes, which is what makes it read as handwriting. The ascender loops are about 55px wide against a 20px stroke so they stay open, and the e and o are small and equal in height so the word reads hello. The footage look is built in code (a warm gradient, a blurred window glow, dark interior shapes, drifting bokeh and a slow push-in), so the white script has a moving, believable image behind it, and a soft shadow under the stroke keeps it legible over the brightest part. After the last stroke the film holds for a beat, a sans line fades up under the script, the plate darkens, and the script moves up and shrinks to sit above the lockup, so the signature stays on screen as part of the brand. There is one accent color, amber #ff9a3c, used only for the dot in the mark.

## Prompt

> Build an 11-second, 1920x1080, 30 fps product film called Script Write-on for a fictional product, Wren (a web browser). Font Inter. The background is a warm blurred footage plate built in code, no video file: a 165deg gradient #5a2a16, #a8552a 28%, #d9843a 55%, #e9a24f 80%, #f1b466; in one group with filter blur(16px) add a pale window glow with three dark bars at the upper right, a dark shelf on the left, a warm lamp glow, a dark table band along the bottom and a plant silhouette at the lower right. Above it, 12 soft bokeh discs of 70-220px (faint bright rim, blur 2px) placed by a seeded mulberry32, each drifting up to 50px sideways and 40px vertically over the film (sine.inOut). The plate pushes in from scale 1 to 1.04 over 0-11s, linear. Add a dark overlay #1a0c06 at 20% and a vignette to rgba(20,8,2,0.5); no film grain. The script word is one hand-drawn centre-line SVG path for hello, viewBox 760x400 at left 580px, top 230px, stroke #fffaf0, 20px, round linecap and linejoin, with CSS drop-shadow(0 8px 12px rgba(40,14,0,0.5)) on its wrapper. The word is about 710px wide: baseline y=300, e and o top y=192, the h and both l reach y=36 with open loops about 55px apart. The o is a closed oval as tall as the e and about 1.1x its width, joined from the second l by a low connector and finished with a short flat flick right; nothing after the second l may rise above the top of the e. Draw loops, joined letters and a crossing at each ascender loop; never trace a font outline. Split the path into five segments at natural pen points: h, h arch plus e, first l, connector plus second l, o plus flick. Each has pathLength=1, stroke-dasharray 1 2 and stroke-dashoffset tweened from 1.01 to 0. Keep every segment at opacity 0 in CSS and set it to 1 with a timeline set at the exact time its draw starts, otherwise a round cap shows as a dot. Start, duration, ease: 0.4s, 0.9s, power1.out; 1.3s, 0.8s, sine.out; 2.1s, 0.48s, power1.out; 2.58s, 0.62s, sine.out; 3.2s, 0.55s, power1.out. At 4.0s the sans line Wren for Windows (Inter 600, 64px, white, centred at top 640px) rises 20px and fades in over 0.8s (power3.out); it clears at 6.5s (0.4s, power2.in). From 6.0 to 7.2s the overlay goes from 20% to 52% (power2.inOut). From 6.6s the script wrapper moves up 60px and scales to 0.8 over 1.0s (power3.inOut). Lockup: a 130px mark (cream #fff8ee rounded square, dark brown #3a1c0e W stroke 9px, one amber #ff9a3c dot top right), the wordmark Wren (Inter 700, 128px, letter-spacing -0.04em) beside it in a row centred at top 530px, and the tagline Browse like you write. (Inter 500, 44px) at top 720px. The mark scales 0.7 to 1 and fades in at 7.3s (0.7s, expo.out), its W draws with the same dash method at 7.45s (0.5s), the wordmark rises 36px and fades in at 7.45s (0.7s, expo.out), the tagline rises 18px at 7.9s (0.55s, power3.out). All settled by 8.45s and held still to 11s. Hidden states in CSS (opacity 0), one baseline set per element, no CSS transform on elements GSAP animates, one paused GSAP 3.14.2 timeline.

## Often confused with

- [Underline Animation](./underline-animation.md): Underline Animation draws a tapered, hand-drawn mark under one word of a headline on paper; here a whole script word is written as one pen path over moving footage and stays above the lockup.
- [Line Drawing Logo Animation](./line-drawing-logo-animation.md): Line Drawing Logo Animation follows a plotter pen that draws a logo and then cuts to the flat mark; here the pen writes a handwritten word in stroke-dashoffset segments on a footage-style background.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/script-write/hyperframes.json (318 B)
- https://motionboard.app/source/script-write/index.html (13.5 KB)
- https://motionboard.app/source/script-write/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "script-write/hyperframes.json" "https://motionboard.app/source/script-write/hyperframes.json"
curl -fsSL --create-dirs -o "script-write/index.html" "https://motionboard.app/source/script-write/index.html"
curl -fsSL --create-dirs -o "script-write/package.json" "https://motionboard.app/source/script-write/package.json"
```

Read `script-write/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
