# Photo Collage Animation

Motionboard shot name: Collage Disperse

Eleven tilted photo cards sit in a tight stack, turn slowly and shuffle. They then fly out to the edges of the frame, partly cropped, and the headline One prompt, a whole scene. settles in the empty centre before the Foley lockup.

- Position in a launch film: Transitions
- Slug: photo-collage-animation
- Preview video: https://media.motionboard.app/collage-disperse.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/photo-collage-animation/
- Film length: 11s, 1920x1080
- Original reference: ElevenLabs SFX v3 (YouTube, 0:18) https://www.youtube.com/watch?v=O4662zuKj2A&t=18s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `collage-disperse`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A tight stack of photos bursts out to the edges of the frame
- The pictures scatter to the sides and a headline lands in the empty middle
- A collage that opens up around one sentence

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. 11 cards drop into one cluster 0–1.3s (0.85s each, 0.05s stagger); the cluster turns −8° to 0° over 0–3.0s and breathes 1 → 1.05 → 0.94 over 0–3.0s; shuffle 1 at 1.5–2.25s and shuffle 2 at 2.1–2.85s; dispersal starts at 3.0s, 1.15s per card with a 0.04s stagger, and the last card lands at 4.55s; headline words rise from 3.75s (0.8s each, 0.09s stagger) and hold to 7.0s; headline and cards leave 7.0–7.9s; mark at 7.95s, wordmark at 8.05s, tagline at 8.15s, all settled by 8.7s and held to the end (2.3s) |
| Easing | Card drop-in, headline words and lockup `cubic-bezier(0.16,1,0.3,1)` (expo.out); cluster turn power1.inOut; breathing sine.inOut; return to scale 1 power2.out; shuffle lift power2.out and drop power2.inOut; dispersal power3.out; drift linear (none); exit power2.in |
| Camera | Locked frame, no camera move. The motion comes from the cluster layer: it turns from −8° to 0° and breathes between scale 1.05 and 0.94 before the burst, then returns to 1 over 3.0–3.6s while the cards fly out. The background colour blobs drift 46px left and 24px down over the 11s (sine.inOut) |
| Subject | 11 photo cards drawn as SVG scenes: hallway, kitchen, street at night, forest, beach, mountain lake, cafe bokeh, desert road, harbor, portrait silhouette, snowy cabin. 6 landscape cards 420x310px and 5 portrait cards 310x400px, each with a 6px white border, an 18px outer radius (12px inside) and a faint diagonal highlight. Cluster offsets within ±90px, rotations −12° to +11°. Edge targets (card centres, px): top (110,130), (500,40), (900,100), (1300,60), (1770,150); sides (70,560), (1860,500); bottom (260,960), (690,1030), (1180,985), (1660,940); scale 0.58–0.78, rotation −10° to +10°; after landing each card drifts 12–22px in x, 14–22px in y and 2–2.5° over the hold. Headline One prompt, a whole scene. at 88px on one line centred at y 540 with 24px between words. Lockup: mark 112px, wordmark 128px, tagline 40px |
| Sync | The cluster squeezes to 0.94 just before the burst at 3.0s, then the dispersal starts at the top card and moves down the pile in 0.04s steps; the first headline word appears at 3.75s while the last cards are still landing (4.55s); the headline and the cards leave together at 7.0s; the lockup starts at 7.95s, 0.05s after the last card is gone (7.9s) |
| Style | Pale blue-cream gradient `#e4ebf6` → `#edf0f5` → `#f5f1e7` with five soft colour blobs and a vignette reaching rgba(60,78,115,0.13); ink `#12151c`, grey `#9aa3b3` for the first two words, one accent blue `#3f5bff` on the mark only; Inter 700; cards with a white border and a two-layer soft shadow (0 2px 6px and 0 22px 46px); no grain |

## Why it works

A dispersal lets one film show many images and still end on one clear sentence: the cards are the evidence and the headline is the claim. The tight stack first reads as a pile of examples. The slow turn, the breathing and two shuffles keep it alive before anything moves outward, and a small squeeze to 0.94 just before the burst gives the dispersal a wind-up. Cards leave top card first in 0.04s steps, so the burst travels through the pile as a wave, and power3.out makes it fast at the start and soft on landing. Each card lands along the frame edge, partly cropped, so the set reads as a wall that continues past the frame while the centre band stays empty. The headline starts at 3.75s while the last cards are still landing, so the eye follows the clearing as it fills. The first two words are grey and the rest are ink, which puts the weight on the end of the sentence. A very slow linear drift keeps the edge cards alive during the 2.1s hold. The 11 scenes differ in colour and light (a warm hallway, a dark street, a green forest, a blue beach), so the edges read as varied. Cards and headline leave together before the lockup begins, so the logo never shares the frame with them. One accent colour, blue #3f5bff, appears only on the mark.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Collage Disperse for a fictional product, Foley (an AI sound designer for video). Background: linear-gradient 165deg #e4ebf6, #edf0f5 at 48%, #f5f1e7, with five soft radial colour blobs on a 2140x1220 layer that drifts 46px left and 24px down over the whole film (sine.inOut), and a vignette reaching rgba(60,78,115,0.13). No grain. Ink #12151c, grey #9aa3b3, one accent blue #3f5bff. Font Inter. Draw 11 photo cards in code as SVG scenes: hallway, kitchen, street at night, forest, beach, mountain lake, cafe bokeh, desert road, harbor, portrait silhouette, snowy cabin. Landscape cards 420x310px (6) and portrait cards 310x400px (5), each with a 6px white border, an 18px outer radius, a 12px inner radius, a faint diagonal highlight and a shadow of 0 2px 6px rgba(40,55,95,0.14) plus 0 22px 46px rgba(40,55,95,0.22). Put all cards in one cluster layer centred on the frame and drive everything from one GSAP timeline with initial states set before it. 0–1.3s: the cards drop in at the centre in a tight stack, offsets within ±90px and rotations from −12° to +11°, each from 44px lower, 9° more rotated and scale 0.84, opacity 0 to 1, 0.85s expo.out, 0.05s stagger. The cluster layer turns from −8° to 0° over 0–3.0s (power1.inOut) and breathes: scale 1 to 1.05 over 0–1.4s, down to 0.94 over 1.4–3.0s (sine.inOut), then back to 1 over 3.0–3.6s (power2.out). Shuffle: at 1.5s the cafe card lifts out (0.3s power2.out, 70px right, 120px up, +8°, scale 1.05), jumps to the top of the stack at 1.8s and drops back over 0.45s (power2.inOut); at 2.1s the night-street card does the same (90px left, 96px up) and finishes at 2.85s. Dispersal at 3.0s: every card flies to its own spot along the frame edges over 1.15s with power3.out, top card first, stagger 0.04s, so the last card lands at 4.55s; scale 0.58 to 0.78 and rotation −10° to +10°. Card centres in px: top (110,130), (500,40), (900,100), (1300,60), (1770,150); sides (70,560) and (1860,500); bottom (260,960), (690,1030), (1180,985), (1660,940). Edge cards are partly cropped by the frame and the centre band stays clear. After landing each card drifts linearly to 7.0s by 12–22px in x, 14–22px in y and 2–2.5° of rotation. Headline One prompt, a whole scene.: Inter 700, 88px, letter-spacing −0.03em, one line centred at y 540, 24px between words; One prompt, in grey, the rest in ink; each word rises 30px and fades in over 0.8s expo.out with a 0.09s stagger from 3.75s, and holds to 7.0s. At 7.0s the words lift 22px and fade (0.45s power2.in, 0.03s stagger) while every card flies 760px straight away from the centre, rotates 8° and fades over 0.65s power2.in, 0.025s stagger starting with the bottom-right card; the frame is clear by 7.9s. Lockup: the Foley mark (112px rounded square #3f5bff, five white bars of different heights, soft blue drop shadow) scales from 0.6 and fades in at 7.95s (0.7s expo.out); its bars grow from 10% to full height from 8.2s (0.5s, 0.05s stagger); the word Foley (Inter 700, 128px, −0.045em) rises at 8.05s (0.65s expo.out); the tagline Sound for every frame. (40px, weight 500, #6b7385) at 8.15s (0.55s). Everything is settled by 8.7s and holds still to 11.0s.

## Often confused with

- [Flipbook Animation](./flipbook-animation.md): Flipbook Burst turns stacked pages like a book, faster and faster, and bursts into a 3D collage behind a wordmark; here the cards stay flat, the stack opens once toward the frame edges and a headline settles in the cleared centre.
- [Showcase Wall](./showcase-wall.md): Showcase Wall drifts a full-screen wall of cards at constant speed and accelerates into one card; here a tight cluster opens outward and leaves the centre empty for a line of text.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/collage-disperse/hyperframes.json (318 B)
- https://motionboard.app/source/collage-disperse/index.html (35.3 KB)
- https://motionboard.app/source/collage-disperse/package.json (305 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "collage-disperse/hyperframes.json" "https://motionboard.app/source/collage-disperse/hyperframes.json"
curl -fsSL --create-dirs -o "collage-disperse/index.html" "https://motionboard.app/source/collage-disperse/index.html"
curl -fsSL --create-dirs -o "collage-disperse/package.json" "https://motionboard.app/source/collage-disperse/package.json"
```

Read `collage-disperse/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
