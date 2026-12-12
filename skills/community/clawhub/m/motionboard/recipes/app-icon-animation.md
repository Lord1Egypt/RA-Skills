# App Icon Animation

Motionboard shot name: Cropped App Icon

A large glossy calculator icon rises from below and settles with a third of it cropped by the left edge, drifting slowly while a light band sweeps its face. A kicker and a two-line title fade in beside it, then the icon slides to centre and shrinks into the Tally lockup.

- Position in a launch film: Ending
- Slug: app-icon-animation
- Preview video: https://media.motionboard.app/app-icon-crop.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/app-icon-animation/
- Film length: 10.5s, 1920x1080
- Original reference: Raycast (YouTube, 0:00) https://www.youtube.com/watch?v=yjZBteRD4vs

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `app-icon-crop`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A big glossy icon sits cropped at the edge while the title fades in beside it
- The icon drifts and a light band sweeps across its face
- The icon slides to the centre and shrinks into the logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.5s. Icon rises 0.1–2.1s (2.0s); reflection band slides 0.1–4.3s; kicker rises at 1.5s (0.9s), title line 1 at 1.75s and line 2 at 1.95s (1.0s each); sweep 1 1.5–2.9s, sweep 2 3.2–4.4s; drift 2.1–4.4s; copy fades out 4.3–4.85s; icon slides to centre and levels 4.3–5.5s (1.2s); icon moves into the lockup slot 5.7–7.0s (1.3s) while the wordmark is uncovered; tagline rises at 6.6s (0.9s); last sweep 6.6–7.9s; lockup holds still from 7.9s to the end (2.6s) |
| Easing | Rise, text rise and the move into the lockup `expo.out`; slide to centre and levelling power3.inOut; sweeps power2.inOut; tilt drift and reflection band linear (none); copy exit power2.in |
| Camera | Locked flat camera. The motion is the icon's own 3D tilt inside a 1800px perspective: it starts at rotateZ -16°, rotateX 30° and rotateY -32° below the frame, settles to -4°, -5° and -17° at 2.1s, drifts to 3°, 4° and -9° by 4.4s, then levels to 0° while it slides to centre |
| Subject | Tally icon 760x760px, rim radius 170px with a body inset 14px (radius 156px), a 3px dark gap ring, eight slabs 6px apart behind it (48px of depth), keys on a 558x602px layer 26px in front of the body, a 732x330px gloss at 30px and a 230x980px specular band skewed -20°. Display 558x140px (radius 32px) showing (48 + 80) × 10 in 30px and 1,280 in 84px with an 8x66px mint cursor; keys 170x130px (radius 38px, gap 24px) in a 3x3 grid: light row − + ×, mid row ÷ % ±, then 0 and a mint = key that spans two columns. At rest the icon centre is at (165, 540), so 215px (28%) is off frame. Kicker NEW EXTENSION 30px with 0.24em tracking at (700, 372); title 124px weight 700 in two lines at x=696. Lockup: mark 260px (scale 0.342) centred at (682, 470), wordmark Tally 230px at x=868, tagline 52px at y=640 |
| Sync | The kicker lands while the first sweep is still crossing the icon (1.5s), so light and text arrive together; the copy has fully settled by 2.95s and the second sweep crosses the icon while the title is held; the wordmark starts to show the moment the mark starts moving left (5.7s), and the last sweep crosses the small mark after it has landed |
| Style | Background `#09090b` with an indigo glow at the left and two faint diagonal beams; icon indigo glass `#4c54a6` to `#15183b` with a white-to-indigo rim; keys `#f6f7ff`, `#5a63a8` and mint `#8bf7d6`; one accent `#4de3b0`; Inter throughout, white `#f5f5f7` title and wordmark at weight 700, tagline `#9aa0b8`; vignette to 55% at the edges, no grain |

## Why it works

The icon is a stack of layers in real 3D, so tilt changes what the eye sees: a bevelled rim, eight thin slabs behind it that read as thickness, a body, the keys raised in front of the body, a soft reflection band and a top gloss. A big object that is cut by the frame edge looks larger than it is, and the viewer reads it as a thing that fills the room. The icon is cropped on the left, so the right two thirds carry the whole glyph and the text has a clear space beside it. Three things move on the face at different speeds: the tilt drifts slowly, the reflection band slides across the whole beat, and a sharp specular band sweeps twice, so the surface always changes a little and never looks printed. The copy comes in after the icon has landed: a mint kicker first, then a two-line title in two steps, and the title is readable for 1.4s or more before the icon leaves. Then the same object becomes the lockup mark, which keeps one idea on screen from start to end. The palette is near-black #09090b, indigo glass and one accent, mint #4de3b0, used for the kicker, the equals key and the display cursor.

## Prompt

> Build a 10.5-second, 1920x1080, 30 fps dark film called Cropped App Icon for a fictional product, Tally (a calculator and unit-converter launcher). Background #09090b with a soft indigo glow at the left and two faint diagonal beams; one accent color, mint #4de3b0; font Inter. Build the icon as stacked layers inside a 760x760px box with perspective 1800px and transform-style preserve-3d: eight rounded slabs (radius 170px) 6px apart behind it for thickness (dark indigo, getting darker with depth); a rim (radius 170px) with a gradient from white through indigo to near-black and back to white; a body inset 14px (radius 156px, indigo gradient #4c54a6 to #15183b, a 3px dark ring around it, an inset top highlight, an inset bottom shadow); a keys layer 26px in front of the body; a reflection band layer (a wide diagonal gradient, background-size 280%) at 28px; a top gloss 732x330px at 30px; and a clipped layer at 32px holding a 230x980px specular band skewed -20° (white at 38% opacity, no blend modes). Keys layer 558x602px: a display 558x140px (radius 32px, dark inset) with (48 + 80) × 10 in 30px and 1,280 in 84px bold, with an 8x66px mint cursor; below it a 3x3 grid of keys 170x130px (radius 38px, gap 24px, each with a hard 10px lower edge and a soft shadow): a light row (− + ×), a mid indigo row (÷ % ±) and then 0 and a mint = key spanning two columns. Draw the key glyphs as 13px round-cap strokes. Beat 1, 0–4.3s: the icon starts below the frame with rotateZ -16°, rotateX 30°, rotateY -32° and rises 0.1–2.1s (expo.out) to a centre of (165, 540), so 215px of it is cropped by the left edge, settling to rotateZ -4°, rotateX -5°, rotateY -17°. From 2.1 to 4.4s the tilt drifts linearly to 3°, 4° and -9°. The reflection band slides across 0.1–4.3s. The specular band sweeps 1.5–2.9s and 3.2–4.4s (power2.inOut). At 1.5s the kicker NEW EXTENSION (30px, 600 weight, 0.24em tracking, mint) rises 26px and fades in over 0.9s; the title Math, right / where you type. (124px, 700, -0.035em, two lines at x=696) rises 34px and fades in at 1.75s and 1.95s over 1.0s each (expo.out). Beat 2, 4.3–7.9s: the copy fades out and rises 14px over 0.45s (power2.in, 0.05s apart). The icon slides to (960, 500), scales to 0.55 and levels its tilt to 0° over 1.2s (power3.inOut). At 5.7s it moves to (682, 470) at scale 0.342 (a 260px mark) over 1.3s (expo.out), while the wordmark Tally (230px, 700, left x=868) is uncovered: put a clip-path inset on the wordmark whose left edge follows the mark's right edge, from 301px to -56px, and set its opacity to 1 over the first 0.12s. The tagline Every sum, one keystroke. (52px, #9aa0b8) rises 16px and fades in at 6.6s over 0.9s. A last specular sweep crosses the mark 6.6–7.9s. After 7.9s nothing moves until 10.5s. Drive everything from one paused GSAP timeline with no CSS animation or random numbers, and add a vignette to 55% at the edges with no grain.

## Often confused with

- [Logo Wordmark Reveal](./logo-wordmark-reveal.md): Logo Wordmark Reveal starts from a flat vector mark and unfolds the wordmark from behind it; here a 3D app icon is cropped by the frame, carries a title, and only then shrinks into the lockup mark.
- [Dock Arrival](./dock-arrival.md): Dock Arrival grows a small icon into a macOS Dock and opens a window with a click; here one large icon fills the frame, is cropped at the edge and turns into the lockup.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/app-icon-crop/hyperframes.json (318 B)
- https://motionboard.app/source/app-icon-crop/index.html (14.0 KB)
- https://motionboard.app/source/app-icon-crop/package.json (302 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "app-icon-crop/hyperframes.json" "https://motionboard.app/source/app-icon-crop/hyperframes.json"
curl -fsSL --create-dirs -o "app-icon-crop/index.html" "https://motionboard.app/source/app-icon-crop/index.html"
curl -fsSL --create-dirs -o "app-icon-crop/package.json" "https://motionboard.app/source/app-icon-crop/package.json"
```

Read `app-icon-crop/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
