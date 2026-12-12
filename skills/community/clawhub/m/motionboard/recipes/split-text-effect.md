# Split Text Effect

Motionboard shot name: Split Word Collage

A huge black word, IMAGINE, fills a white frame, then splits in the middle. A fanned stack of five image cards rises into the gap, the top card lifts away four times, and the stack bursts into a ten-card collage above and below the word. The halves close, the word becomes Imagine anything., and the Tint lockup follows.

- Position in a launch film: Transitions
- Slug: split-text-effect
- Preview video: https://media.motionboard.app/split-word.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/split-text-effect/
- Film length: 11s, 1920x1080
- Original reference: ElevenLabs Huedini (YouTube, 0:02) https://www.youtube.com/watch?v=xEeTA9I8W4k&t=2s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `split-word`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The word cracks open and a stack of pictures rises through the gap
- The top picture flicks away to show the next one, then they all burst into a collage
- The word closes up and turns into the headline Imagine anything.

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. IMAGINE settles 0–1.0s; split 1.1–1.9s (0.8s); five cards rise 1.65–2.8s (0.9s each, 0.07s apart); four lifts at 2.8, 3.15, 3.5 and 3.85s (0.35s each); hold to 4.4s; burst from 4.4s (0.03s stagger, all ten cards placed by about 5.7s); halves close 4.85–5.55s (0.7s); the word fades 5.6–5.95s; Imagine anything. in 5.75–6.3s and held to 7.6s; collage drifts 5.75–7.65s; cards clear 7.55–8.17s; lockup 8.22–8.75s and held to the end (2.25s) |
| Easing | Split and close `power3.inOut`; scale settle, card rise, the vertical burst move, line and lockup entrances expo.out; lift up power2.out, drop behind the stack power3.out, stack shift power2.inOut; sideways burst move power2.out; drift sine.inOut; clear power2.in |
| Camera | Locked camera with no pan or zoom. The only camera-like move is the word's scale settle from 1.07 to 1 over 0–1.0s, so the first frame already shows the whole word. Flat frame: no depth of field, no grain, no vignette |
| Subject | IMAGINE at 310px, weight 800, letter-spacing −0.04em, cut into IMAG and INE at x 1101; each half moves 200px, so the gap is 400px wide. Five cards of 360x460px with 24px corners, drawn at scale 0.9 (about 324x414px) and centred at (1101, 540), fanned at rotations 1.5°, −4°, 4.5°, −6° and 6° with offsets up to 22px. The burst uses ten cards (the five plus five more) landing at scales 0.62–0.86 and rotations of 4–9° either way: the top five centred at y 110–175 and the bottom five at y 900–990, so no card enters the word's band (y 400–680). Replacement line Imagine anything. at 120px, weight 750. Lockup: 132px mark, Tint at 150px, tagline at 46px |
| Sync | The cards start rising at 1.65s while the halves are still moving, so the gap is filled the moment it exists. Every lift lands on a 0.35s beat. The burst starts 0.2s after the last lift settles; the halves close at 4.85s, after the first cards have left the band, and the word fades 0.05s after they finish closing. Imagine anything. starts at 5.75s while the word is still fading and lands in a centre that is already clear |
| Style | White background `#ffffff`, ink `#0b0b0f`, one accent violet `#5b3dff`; Inter throughout, 800 for the split word and 750 for the line; cards with 24px corners, a 1.5px hairline ring and a large soft shadow; the ten images are SVG scenes drawn in code with gradients (sunset, portrait silhouette, neon city, flower macro, sea, aurora, dunes, forest, gradient mesh, arch), no photos |

## Why it works

The word is cut in the middle, so the gap is the only place the eye has to look, and the cards rise into exactly that space. The two halves keep their baseline and move only along x by the same 200px, so the word still reads as one word with a hole in it. The cards are 360x460px with a hairline ring and a soft shadow, so the stack reads as physical objects on flat white, and each card is its own colour world (sunset, portrait, neon city, flower, sea), so every lift away shows something new. Four lifts of 0.35s each give a steady beat while the stack stays in place. The burst sends each card up or down out of the word's band first and only then sideways, so no card crosses the letters while the halves are still apart, and the halves close only after the cards are clear. The closed word is replaced by Imagine anything. once the collage is placed, so the headline has the centre of the frame to itself. There is one accent colour, violet #5b3dff, used on the word anything. and the mark; the images supply all the other colour.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Split Text Effect for a fictional product, Tint (an AI image tool). Background #ffffff, ink #0b0b0f, one accent violet #5b3dff, font Inter. Use HTML and one paused GSAP timeline, with no CSS animations and no random numbers. Centre the word IMAGINE at 310px, weight 800, letter-spacing -0.04em, as two absolutely positioned halves: IMAG right-aligned so it ends at x 1101, and INE left-aligned so it starts at x 1101, both in a 310px line box centred on y 540. The whole word is visible at frame 0 and settles its scale from 1.07 to 1 over 0–1.0s with expo.out. At 1.1s split it: IMAG moves -200px and INE +200px over 0.8s with power3.inOut, which opens a 400px gap centred at x 1101. Draw 10 image cards in code as inline SVG scenes, each 360x460px with 24px corners, a 1.5px hairline ring and a soft shadow: sunset, portrait silhouette, neon city, flower macro and sea (these five form the stack), then aurora, dunes, forest, gradient mesh and arch (these five wait hidden under the stack). Place the five stack cards at scale 0.9 centred at (1101, 540) in five slots from top to bottom: rotation 1.5°, -4°, 4.5°, -6°, 6° and offsets (0, 0), (14, 7), (-16, 12), (22, 17), (-22, 22). From 1.65s each card rises from 780px below with expo.out over 0.9s, bottom card first, 0.07s apart. Then shuffle four times at 2.8, 3.15, 3.5 and 3.85s: the top card lifts 300px, 36px to the right and +9° over 0.15s (power2.out), drops behind the stack by switching z-index, and lands in the bottom slot over 0.2s (power3.out); every other card moves up one slot over 0.3s (power2.inOut), starting 0.04s after the lift begins. At 4.4s burst: show the five hidden cards, then send all ten to collage spots with a 0.03s stagger. Each card first moves in y and takes its final rotation and scale over 0.7s (expo.out), and starts its x move 0.25s later over 0.8s (power2.out), so it leaves the word's band while still inside the gap. Spots (centre y, scale): the top row at y 110–175 across the width with scales 0.68–0.86, the bottom row at y 900–990 with scales 0.62–0.84, rotations between -9° and 9°. Keep every card out of y 400–680 until the word has been replaced. At 4.85s close the halves back to x 0 over 0.7s (power3.inOut). At 5.6s fade IMAGINE out with a 26px lift (0.35s, power2.in). At 5.75s bring in Imagine anything. at 120px, weight 750, centred on y 540, with the word anything. in violet, rising 30px over 0.55s with expo.out. Let the cards drift by up to 16px, 12px and 2° with sine.inOut over 5.75–7.65s. At 7.55s clear the cards (0.42s, power2.in, scale x0.75, opacity 0, 0.02s apart) and fade the line at 7.6s. Lockup from 8.22s: a 132px violet droplet mark (0.5s, expo.out), Tint at 150px, weight 800 (8.3s, 0.45s) and Words in, colour out. at 46px in grey (8.38s, 0.35s). Hold the lockup completely still to 11s.

## Often confused with

- [Text–Object Interleave](./text-object-interleave.md): Text–Object Interleave puts an object inside a sentence or passes a word through an object; here one word splits to make room for a stack of cards, and the same word closes again before the line changes.
- [Flipbook Animation](./flipbook-animation.md): Flipbook Animation collapses a board of cards into a book and flips the pages into a 3D collage; here the cards sit in a flat stack in a gap in the type, lift away one by one and scatter in 2D around the headline.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/split-word/hyperframes.json (318 B)
- https://motionboard.app/source/split-word/index.html (25.6 KB)
- https://motionboard.app/source/split-word/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "split-word/hyperframes.json" "https://motionboard.app/source/split-word/hyperframes.json"
curl -fsSL --create-dirs -o "split-word/index.html" "https://motionboard.app/source/split-word/index.html"
curl -fsSL --create-dirs -o "split-word/package.json" "https://motionboard.app/source/split-word/package.json"
```

Read `split-word/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
