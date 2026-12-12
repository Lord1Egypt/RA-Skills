# Before and After Slider

Motionboard shot name: Grade Slider

A flat, noisy lake photo sits under a Before tag while a cursor takes the handle of a divider, drags it to the right edge to reveal the graded After, pulls it back part way and leaves it in the middle with two result chips, then the Prism lockup appears.

- Position in a launch film: Product reveal
- Slug: before-and-after-slider
- Preview video: https://media.motionboard.app/before-after.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/before-and-after-slider/
- Film length: 11s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `before-after`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A divider with a round handle sweeps across a photo and the sharp, colourful version appears behind it
- The cursor holds the handle while it goes to the right edge, back left part way and then to the middle
- Before and After tags and two result chips stay on the picture, then the Prism lockup appears

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. The frame settles 0–1.4s; the divider fades in 0.35–0.75s; the cursor appears at 0.6s (0.25s), reaches the handle by 1.4s (0.8s) and presses at 1.45s (0.08s); sweep to the right edge 1.55–3.15s (1.6s); hold 3.15–3.8s; back to x=330px 3.8–5.1s (1.3s); hold 5.1–5.35s; settle at x=780px 5.35–6.35s (1.0s); release at 6.4s (0.25s); cursor leaves 6.6–7.05s; chips at 6.45s and 6.65s (0.6s each); scene leaves 7.3–7.9s (0.6s); mark at 8.0s (0.6s), wordmark at 8.08s (0.6s), tagline at 8.2s (0.55s), held still 2.25s to the end |
| Easing | Sweep to the right edge and back power2.inOut; settle in the middle power3.inOut; settle-in of the frame, chips, mark, wordmark and tagline `cubic-bezier(0.16,1,0.3,1)` (expo.out); cursor approach power3.out, cursor exit power2.in; release `back.out(2)`; scene exit power2.in; Original/Enhanced pill cross-fade power2.out (0.25s) |
| Camera | Locked, flat frame. The only camera-like move is the frame settling from 1.035x to 1x over 0–1.4s, and the whole scene scaling to 0.965x while it fades 7.3–7.9s |
| Subject | Image frame 1560x810px at (180px, 150px), radius 28px. Two SVG layers of one mountain lake at dusk (horizon at y=465px, sun glow at x=400px, far peak near x=1100px, three ridges from seeds 7, 19 and 41, 15 left and 9 right pines from seed 88, 48 ripples from seed 311). The After layer sits on top with `clip-path: inset(0px Rpx 0px 0px)`, where R = 1560 − x, and starts fully clipped (R=1560px). Divider line 6px wide, handle a 112px white circle with two 6px chevrons. Tags 56px high with 30px 600 text: Before top right, After top left. Header 52px high: 48px mark, Prism 34px 700, file name 26px, pill 264x52px. Chips 60px high, 28px 600: Noise −82% and Sky recovered, at left 220px, top 790px and 864px |
| Sync | Divider, clip edge and cursor share one tween time and ease for every leg. The pill flips to Enhanced at 2.35s, the midpoint of the first sweep, when the divider is at x=780px. The After tag shows as the divider passes it. The handle is released at 6.4s, 0.05s after it settles, and the chips come in after the release (6.45s and 6.65s) |
| Style | Paper `#eceef1` (radial `#f6f7f9` to `#e2e5ea`), ink `#0d0f14`, one accent indigo `#5a4df5`; Inter only. After sky `#161447`, `#43308a`, `#a4468f`, `#f0745c`, `#ffb26b` with 24 stars, rim light `#ffc58a` and a vignette; Before sky `#5a5c64` to `#a39b94`, blurred 1.7px, a `#b9b4ae` haze at 0.16 and a 0.75-opacity overlay grain (fractal noise 0.9, 2 octaves, saturation 0.25). Mark is a 150px indigo-gradient rounded square with a white prism and rays, wordmark Prism 150px 700, tagline Every photo, finished. at 48px 500; 0.05 grain and a light vignette |

## Why it works

The divider is one object. The line, the round handle and the clip edge of the After layer all take the same x from tweens with the same duration and ease, and the cursor takes it too, so the thing the eye follows and the thing that changes never drift apart. Both versions are the same drawing with the same geometry, so the only difference between left and right is the grade, and the eye reads that difference as the product's work. The Before is grey, soft and noisy and the After has a saturated sky and sharp ridges, so the first half second of the sweep already shows a result. The sweep crosses the full width first so the viewer sees the whole After once, goes back part way to show the Before again, and settles in the middle, where both halves, both tags and the two result chips are in frame together. The cursor holds the handle for the whole move, which tells the viewer the slider can be dragged. The Original pill flips to Enhanced at the exact midpoint of the first sweep, so the label and the picture change at the same moment. The film has one accent, indigo #5a4df5, used for the After tag, the Enhanced pill, the chip ticks and the mark.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Grade Slider: a before-and-after comparison slider over one photo, in the style of the standard web comparison widget. The fictional product is Prism, an AI photo editor. Background paper #eceef1 (radial #f6f7f9 to #e2e5ea), ink #0d0f14, one accent indigo #5a4df5, Inter only.
>
> Picture: draw one mountain lake at dusk twice as 1560x810 SVG (markup generated in JS with a seeded mulberry32 PRNG; no external images). Horizon y=465px, sun glow at x=400px, three ridges made by midpoint displacement (seeds 7, 19, 41; the far ridge has a peak near x=1100px, the mid ridge near x=820px), the ridges mirrored and blurred as a lake reflection, 48 horizontal ripple bars, sun streaks, a dark bank plus about 24 pines in the lower corners, clouds blurred 12px, three birds. Both versions use the same geometry. After: sky #161447, #43308a, #a4468f, #f0745c, #ffb26b, 24 stars, a thin rim light #ffc58a on the ridges, a vignette. Before: grey sky #5a5c64 to #a39b94, desaturated ridges and water, the whole drawing blurred 1.7px, a #b9b4ae haze at 0.16 opacity, and an overlay-blended fractal-noise layer (baseFrequency 0.9, 2 octaves, saturation 0.25, opacity 0.75).
>
> Frame: 1560x810px at (180px, 150px), radius 28px, overflow hidden, soft shadow. Before is the base layer; After sits on top with clip-path inset(0px 1560px 0px 0px) in CSS, so the film opens on the Before. Tags 56px high, 30px 600: Before top right (dark translucent), After top left (accent), each inside its own layer. Above the frame a 52px header: a 48px mark, Prism 34px 700, the file name dusk-lake.dng at 26px, and a 264x52px pill reading Original that cross-fades to Enhanced.
>
> Divider: a wrapper at the frame's top-left that GSAP moves in x, holding a 6px white line the full frame height and a 112px white circle handle with two 6px chevrons at mid-height. Every leg tweens three things with the same duration and ease: the divider x, the After layer clip-path inset(0px (1560 − x)px 0px 0px), and the cursor x (tip 16px right of and 20px below the handle centre). The frame settles from 1.035x to 1x over 0–1.4s (expo.out). The divider fades in at 0.35s; the cursor fades in at 0.6s and moves to the handle by 1.4s (power3.out), then presses at 1.45s (cursor scale 0.86, handle 0.92). Legs: 1.55–3.15s to x=1560 (power2.inOut); 3.8–5.1s to x=330 (power2.inOut); 5.35–6.35s to x=780 (power3.inOut). The pill flips to Enhanced at 2.35s over 0.25s. Release at 6.4s (back.out(2)); the cursor drifts 90px right and 80px down and fades 6.6–7.05s.
>
> Chips: two 60px-high white pills with an indigo tick and 28px 600 text, Noise −82% and Sky recovered, at left 220px, top 790px and 864px, rising 18px and fading in over 0.6s (expo.out) at 6.45s and 6.65s. The whole scene scales to 0.965x and fades 7.3–7.9s (power2.in).
>
> Lockup on the cleared paper, from 8.0s: a 150px indigo-gradient rounded-square mark with a white prism and rays (scale 0.82 to 1 over 0.6s), the wordmark Prism (150px, 700, tracking −0.045em, rising 22px from 8.08s over 0.6s) and the tagline Every photo, finished. (48px 500, the last word bold in #4a3fe0, rising 16px from 8.2s over 0.55s), all expo.out and held still to 11s. Add a 0.05 overlay grain and a light vignette.
>
> Constraints: deterministic, one paused GSAP timeline; hidden states in CSS; .to tweens with explicit end values; no CSS transform on GSAP-animated elements; no random, Date or requestAnimationFrame.

## Often confused with

- [Locked-Layout Reskin](./locked-layout-reskin.md): Locked-Layout Reskin keeps the layout fixed and hard-cuts between colour schemes every 6–10 frames; here one picture is revealed by an eased divider that moves continuously, so both versions stay on screen together.
- [X-Ray Effect](./x-ray-effect.md): X-ray Dissolve cross-dissolves two versions of a device from one camera position; here a hard vertical edge moves across a single picture and the viewer compares the two grades side by side.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/before-after/hyperframes.json (318 B)
- https://motionboard.app/source/before-after/index.html (24.4 KB)
- https://motionboard.app/source/before-after/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "before-after/hyperframes.json" "https://motionboard.app/source/before-after/hyperframes.json"
curl -fsSL --create-dirs -o "before-after/index.html" "https://motionboard.app/source/before-after/index.html"
curl -fsSL --create-dirs -o "before-after/package.json" "https://motionboard.app/source/before-after/package.json"
```

Read `before-after/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
