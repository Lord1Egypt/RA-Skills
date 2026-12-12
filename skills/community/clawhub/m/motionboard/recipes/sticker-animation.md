# Sticker Animation

Motionboard shot name: Sticker Slap

A closed slate laptop lid sits on white. Twelve die-cut stickers drop onto it one by one, each squashing on contact and leaving a soft shadow, until the lid is nearly covered. A white card with the Nimbus mark, wordmark and tagline slaps on last and holds still.

- Position in a launch film: Ending
- Slug: sticker-animation
- Preview video: https://media.motionboard.app/sticker-slap.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/sticker-animation/
- Film length: 10.4s, 1920x1080
- Original reference: Apple MacBook Neo (YouTube, 0:19) https://www.youtube.com/watch?v=bg3iEHHTGtQ&t=19s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `sticker-slap`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Stickers slap onto the laptop lid one after another on a beat
- Each sticker squashes on contact and leaves a soft shadow
- The last slap is a white card with the product name

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.4s. Lid rises 0.05–1.2s. Twelve stickers make contact every 0.42s from 1.10s to 5.72s; each falls for 0.22s before contact, squashes for 0.07s, rebounds for 0.1s and settles over 0.25s. Pause 5.72–6.6s. The card makes contact at 6.6s (fall 0.26s). The mark pops in at 6.9s (0.55s), the wordmark slides in at 7.02s (0.6s) and the tagline rises at 7.32s (0.55s). The lockup is still from 7.9s to 10.4s (2.5s) |
| Easing | Fall power2.in; squash power1.out; rebound, settle and shadow tightening power2.out; lid rise, wordmark and tagline expo.out; mark pop back.out(1.8); camera push power1.inOut; sheen linear |
| Camera | Flat top-down view, centred. One slow push from 1.00x to 1.03x over 0–7.9s (power1.inOut), then the frame holds still for the last 2.5s. The lid drops 3px on each sticker contact (0.05s down, 0.3s back, power2.out) and 7px on the card |
| Subject | Lid 1320x850px, corner radius 46px, at left 300px and top 110px, a matte slate gradient at 160° from `#5b6b8e` through `#4b5979` to `#3f4c69`, a 2px light top edge and a darker `#2f3a54` edge 12px lower for thickness. A debossed cloud mark, 200x140px, sits in the centre. Twelve die-cut stickers drawn in SVG with a 13px white border, a hairline at 16% black and a diagonal gloss: smiley, coffee cup, hello bubble, rainbow with clouds, ringed planet, pixel heart, lightning bolt, SHIP IT label, cat face, star, v2 badge and cloud face, 190–400px wide, turned -12° to 14°. Final card 880x380px, radius 46px, white, with a 144px mark, the 168px wordmark nimbus and the 42px tagline Make it yours. |
| Sync | On every landing the squash, the shadow reaching its darkest opacity (50%) and the lid drop start on the same contact frame. The card's mark, wordmark and tagline arrive 0.3s, 0.42s and 0.72s after the card lands, and the camera push ends as the tagline finishes at 7.9s |
| Style | Seamless white floor, a radial gradient from `#ffffff` to `#eceef3`, with a soft shadow under the lid; one slate lid colour, ink `#14161f` and grey `#6b7185` for the card text, a blue mark gradient from `#7db3ff` to `#3a63f0`; Inter 700 for the wordmark and Inter 800 for sticker text (hello 96px italic, SHIP IT 72px, v2 112px); static film grain at 5% and a vignette at 11% |

## Why it works

The stickers land one at a time on a fixed 0.42s beat, so the viewer gets one clear event per beat and can count the pile growing. Each landing carries the same cues in the same order: a fall from above at 1.28x scale with a slight turn, a 2-frame squash (scaleX 1.07, scaleY 0.90) on contact, a small rebound and a settle, and a shadow that goes from large and faint to tight and dark on the contact frame. The lid drops 3px on the same frame, which tells the eye the stickers have weight. The twelve designs differ in shape, colour and outline (a round smiley, a wide bubble, a tall bolt, a pixel heart), so no two landings look alike, and all share a white die-cut border and a gloss highlight, so they read as one set of vinyl stickers. They land around a clear centre, which keeps the embossed mark visible until the last beat. The final slap is a white card, larger and heavier than the stickers with a 7px jolt, and it carries the lockup, so the product name arrives with the same gesture as everything before it.

## Prompt

> Build a 10.4-second, 1920x1080, 30 fps product film called Sticker Slap for a fictional laptop brand, Nimbus. Use one paused GSAP 3.14.2 timeline in HyperFrames; every change comes from the timeline. The frame is a seamless white floor (radial gradient from #ffffff to #eceef3) and the subject is a closed laptop lid seen from above, centred: 1320x850 px, corner radius 46 px, a matte slate gradient at 160° from #5b6b8e through #4b5979 to #3f4c69, a 2 px light line on the top edge, a darker #2f3a54 edge 12 px lower for thickness and a soft shadow on the floor. A debossed cloud mark (200x140 px) sits in the middle of the lid, and a faint white diagonal sheen (10% opacity) drifts across the lid for the whole film. Draw twelve die-cut stickers in SVG, each with a 13 px white border, a hairline at 16% black and a gloss gradient in the upper left: a smiley, a coffee cup, a speech bubble saying hello, a rainbow between two clouds, a ringed planet, a pixel heart, a lightning bolt, a SHIP IT label, a cat face, a star, a v2 badge and a cloud face, 190–400 px wide, in varied colours and turned between -12° and 14°. Give each sticker its own blurred shadow element (5 px blur) under it. Place them around the edges and corners and keep the centre free so the mark stays visible; landing order is stacking order, and each sticker lands in a different part of the lid than the one before. Timeline: the lid rises from 60 px below at 0.94x and fades in over 0.05–1.2 s (expo.out). Sticker i makes contact at 1.10 + 0.42·i s (last at 5.72 s). Each falls 80 px over 0.22 s (power2.in) from 1.28x scale with 12° extra rotation, fading in during the first 0.08 s; on contact it squashes to scaleX 1.07 and scaleY 0.90 in 0.07 s (2 frames), rebounds to scaleX 0.965 and scaleY 1.03 with 1.4° of counter-rotation in 0.1 s, then settles in 0.25 s (power2.out). The shadow starts at 1.4x scale, offset down and right, and rises to 16% opacity during the fall; at contact it goes to scale 1.02, 3 px below the sticker and 50% opacity, then relaxes to 36% over 0.3 s. On every contact the whole lid drops 3 px in 0.05 s and returns in 0.3 s (power2.out). Hold from 5.72 to 6.6 s. At 6.6 s a white 880x380 px card (radius 46 px, a 2 px #e9ebf2 inner outline) lands in the centre, falling 150 px from 1.4x scale and -5° over 0.26 s, with a squash of 1.035 and 0.94, a 7 px lid drop and a larger shadow (9 px blur). Then the mark (a 144 px rounded square with a blue gradient from #7db3ff to #3a63f0 and a white cloud) pops in at 6.9 s (0.55 s, back.out(1.8)), the wordmark nimbus (Inter 700, 168 px, letter-spacing -0.055em, #14161f) slides in 28 px from the left at 7.02 s (0.6 s, expo.out) and the tagline Make it yours. (Inter 500, 42 px, #6b7185) rises 16 px at 7.32 s (0.55 s, expo.out). A slow camera push from 1.00x to 1.03x runs 0–7.9 s (power1.inOut), and the film holds still for the last 2.5 s. Add a static film grain at 5% opacity and a vignette that darkens the corners by 11%. Hide every element in CSS with opacity 0 and reveal it with .to() tweens that name the final opacity. Use Inter for all text. For your own product, replace the lid colour, the mark, the wordmark, the tagline and the sticker designs.

## Often confused with

- [Pile-up and Clear](./pile-up-and-clear.md): Pile-up and Clear stacks items on a screen until it is full and then wipes it in one step; here the stickers land on one product surface and stay, and the last slap is the lockup card.
- [Dispense Line-up](./dispense-line-up.md): Dispense Line-up slides accessories out of one object into a tidy row; here the stickers drop in from above on a beat, overlap at different angles and cover the surface.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/sticker-slap/hyperframes.json (318 B)
- https://motionboard.app/source/sticker-slap/index.html (24.4 KB)
- https://motionboard.app/source/sticker-slap/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "sticker-slap/hyperframes.json" "https://motionboard.app/source/sticker-slap/hyperframes.json"
curl -fsSL --create-dirs -o "sticker-slap/index.html" "https://motionboard.app/source/sticker-slap/index.html"
curl -fsSL --create-dirs -o "sticker-slap/package.json" "https://motionboard.app/source/sticker-slap/package.json"
```

Read `sticker-slap/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
