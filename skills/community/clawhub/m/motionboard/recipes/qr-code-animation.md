# QR Code Animation

Motionboard shot name: QR End Card

A light end card for Tide: the mark, the name, a two-line pitch and two store buttons on the left, a large white card on the right. The three corner squares of a QR code land, the rest of the code fills in along a diagonal, the Tide mark pops in at its centre, and one scan beam sweeps it from top to bottom before the card holds still. The code is real and opens motionboard.app; the Linear card in the original is static, so the build-in is our recreation.

- Position in a launch film: Ending
- Slug: qr-code-animation
- Preview video: https://media.motionboard.app/qr-endcard.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/qr-code-animation/
- Film length: 10.5s, 1920x1080
- Original reference: Linear Mobile (YouTube, 0:48) https://www.youtube.com/watch?v=xZJZJ7G0J8Y&t=48s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `qr-endcard`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A QR code builds itself module by module next to the app name
- A light band scans down the code once and the card holds
- A download end card with the app name, a two-line pitch and two store buttons

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.5s. Card rises 0.2–1.3s; mark tile 0.5–1.3s, the word Tide 0.7–1.6s, pitch lines 1.1–2.0s and 1.3–2.2s, store buttons 1.8–2.6s and 1.95–2.75s; three finder patterns land at 1.4s, 1.55s and 1.7s (0.6s each); data modules build 2.4–3.65s; centre tile pops in 4.1–4.8s; scan beam 5.2–7.2s; ring pulse 7.1–8.0s; the card holds still from 8.0s to the end |
| Easing | Card rise, word, pitch lines and buttons use expo.out; mark tile uses back.out(1.6); finder patterns use back.out(1.8); modules use back.out(2) over 0.3s each; centre tile uses back.out(2.2); scan beam uses power1.inOut over 2.0s; ring pulse and halo use power2.out |
| Camera | Locked camera with no drift or zoom. The 29x29 matrix is generated from a constant of 29 strings, and a seeded PRNG (mulberry32) gives each module a small start offset, so every frame is repeatable |
| Subject | White card 700x700px with 56px corners at (1070, 190). QR 580x580px inside it: 29x29 modules on a 20px grid, each an 18px rounded square with a 5px radius, with a 3-module (60px) quiet zone. The matrix encodes https://motionboard.app with error correction H. Centre tile 128px with 36px corners holding a 94px teal tile and a 62px wave mark, inside the middle 7x7 modules (140px). Left column at x=140: 132px mark tile with 38px corners, Tide at 132px weight 800, a two-line pitch at 54px weight 700, two pill buttons 104px high with 32px labels and 46px icons |
| Sync | The finder patterns settle at 2.3s, before any data module, so the shape reads as a QR code at once; the data modules start 0.1s later at 2.4s; the centre tile pops 0.45s after the last module settles (3.65s to 4.1s); the scan starts 0.4s after the tile settles (4.8s to 5.2s); the ring pulses as the beam leaves at 7.1s; the line Scan to download. is on screen from 2.2s, so the words are already there when the code is built |
| Style | Paper `#eceef1`, ink `#0d0f13`, one accent teal `#0d9488` (`#0b7f75` for the second pitch line); Inter, weights 600–800; card shadow 0 50px 110px at 16% ink; a teal halo behind the card at 20% and a vignette at 7% at the edges; no grain |

## Why it works

The code is the subject and it builds in the order a scanner finds it. The three finder patterns land first, so the viewer reads a QR code before it is complete. The data modules then fill in along a diagonal from the top left, which reads as one wave that ends in the bottom right corner. The centre tile pops in after the pattern is already readable, and one scan beam sweeps the code once to say what it is for. The code is real and scannable at every moment it is complete: dark modules on white, a 3-module quiet zone, error correction H, and the centre tile covers no more than the middle 7x7 modules. The text sits left and the code right, so the eye reads the pitch while the code builds, and the card holds still for the last 2.5s, long enough to point a phone at it. Two colours carry the frame, ink #0d0f13 and one teal accent #0d9488, on paper #eceef1.

## Prompt

> Build a 10.5-second, 1920x1080, 30 fps light product end card called QR Code Animation for a fictional product, Tide (a mobile task app). Paper #eceef1, ink #0d0f13, one accent teal #0d9488, font Inter. Left column at x=140, centred vertically: a 132px teal mark tile (38px corners, three white wave strokes) next to the word Tide at 132px, weight 800, letter-spacing -0.045em; below it two pitch lines at 54px, weight 700: Your tasks, in your pocket. in ink and Scan to download. in #0b7f75; below that two ink pill buttons, 104px high, each with a 46px download-arrow icon and a 32px white label (Download for iOS, Get it for Android), generic shapes with no store logos. Right: a white card 700x700px with 56px corners at (1070, 190) and a soft shadow (0 50px 110px at 16% ink). Inside it a QR code 580x580px with 60px of padding, which leaves a 3-module quiet zone. Generate a real QR code for your own URL with error correction H (this film uses https://motionboard.app, 29x29 modules) and paste its rows into the file as a constant of 29 strings of 0 and 1. Draw each dark module as an 18px rounded square (5px radius) on a 20px grid, and put each of the three 7x7 finder patterns in its own wrapper so it can scale as one. Use one paused GSAP timeline, hide everything in CSS with opacity 0 and tween to explicit end values. Card rises from 56px below 0.2–1.3s (expo.out); a teal halo (radial gradient, 1240px, 20% opacity, centred behind the card) fades in 0.4–2.4s; the mark tile scales 0.5→1 at 0.5s (0.8s, back.out(1.6)); Tide, the two pitch lines and the two buttons rise 44px and fade in at 0.7s, 1.1s, 1.3s, 1.8s and 1.95s (0.8–0.9s each, expo.out); the three finder patterns scale 0.2→1 at 1.4s, 1.55s and 1.7s (0.6s each, back.out(1.8)); every other dark module scales 0→1 over 0.3s (back.out(2)) starting at 2.4s + ((row + col) / 56) × 0.82s + a seeded random (mulberry32) × 0.12s, so a diagonal wave crosses the code and finishes at about 3.65s. At 4.1s a 128px white tile with 36px corners, holding a 94px teal tile and a 62px wave mark, pops in at the centre (0.7s, back.out(2.2)); it covers no more than the middle 7x7 modules. Scan: a 240px tall band across the card, clipped to the card, with a gradient from transparent to 30% teal and a 5px solid teal edge with an 18px glow, moves from above the card to below it over 5.2–7.2s (power1.inOut), fading in at the start and out from 6.95s. At 7.1s a 5px teal ring the size of the card scales to 1.07 and fades from 55% to 0 over 0.9s (power2.out). From 8.0s to 10.5s nothing moves: the held card is the lockup. Keep the code dark on white so it scans, and test it with a phone. Add a vignette at 7%, no grain, and no CSS transforms on elements that GSAP animates.

## Often confused with

- [Dot Matrix Animation](./dot-matrix-animation.md): Dot Matrix Animation snaps a graphic onto a round dot display that keeps changing; in QR Code Animation the grid is a real, scannable code that builds in once on a diagonal and then holds still as the end card.
- [Logo Wordmark Reveal](./logo-wordmark-reveal.md): Mark-to-Wordmark Unfold ends on a mark and a name; here the end card also carries a two-line pitch, two store buttons and a QR code that builds in module by module next to the mark.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/qr-endcard/hyperframes.json (318 B)
- https://motionboard.app/source/qr-endcard/index.html (12.5 KB)
- https://motionboard.app/source/qr-endcard/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "qr-endcard/hyperframes.json" "https://motionboard.app/source/qr-endcard/hyperframes.json"
curl -fsSL --create-dirs -o "qr-endcard/index.html" "https://motionboard.app/source/qr-endcard/index.html"
curl -fsSL --create-dirs -o "qr-endcard/package.json" "https://motionboard.app/source/qr-endcard/package.json"
```

Read `qr-endcard/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
