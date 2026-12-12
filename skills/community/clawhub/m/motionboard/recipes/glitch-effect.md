# Glitch Effect

Motionboard shot name: Glitch Out

A dark Vanta threat monitor shows a green status dot, a live line chart and three stat tiles. The picture then breaks up in short bursts: horizontal slices slide sideways, rectangular blocks flash in cyan, magenta and white, and one frame drops to black. The panel falls apart into black, and the Vanta lockup glitches in and settles clean.

- Position in a launch film: Ending
- Slug: glitch-effect
- Preview video: https://media.motionboard.app/glitch-out.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/glitch-effect/
- Film length: 10s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `glitch-out`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The dashboard tears into sliding strips and coloured blocks, clears for a moment, then tears again
- The screen breaks up, cuts to black, and the logo glitches in
- Digital corruption that settles into a clean logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10s. Panel fades and scales in 0–0.9s; line chart draws 0.5–2.8s; stat tiles fade in from 0.7s (0.12s stagger, 0.4s each); events count 2.38M→2.41M over 0.8–3.0s; burst 1 at 3.03–3.10s (2 frames); burst 2 at 3.13–3.33s (6 frames); frame hold 3.33–3.43s; burst 3 at 3.53–3.73s (6 frames); one black frame at 3.73s; burst 4 at 3.87–4.07s (6 frames); frame hold 4.07–4.13s; panel break-up 4.17–4.53s; black from 4.53s; lockup glitches in 4.9–6.83s; clean lockup holds 6.83–10s |
| Easing | No easing between glitch frames: bands and blocks jump in hard steps and hold for 2–3 frames. Panel entrance and tile fades use power3.out; the chart line uses an ease-out of power 1.6; the status ring pulses on a 1.1s linear loop. During the lockup glitch the band shift falls as (1 − progress)^1.3 and the share of visible bands rises with a smoothstep over the first 62% of the glitch; the break-up shift grows as 40 + 300q + 2400q³ px, with q running 0→1 |
| Camera | Locked camera with no push or drift. The picture is composed on one 1920x1080 canvas; the panel sits centred at 1240x700px (x 340–1580, y 190–890) |
| Subject | Vanta threat monitor card, 1240x700px with a 22px corner radius: a 48px crescent mark and Threat monitor at 44px, Last 60 min at 28px, a 32px green dot with All systems normal at 34px, a live line chart (4px line, area fill, glowing head dot) and three tiles with numbers at 56px and labels at 28px: 2.41M Events scanned, 0 Open threats, 99.99% Uptime. Glitch: 14–22 horizontal bands 8–90px tall over y 180–900, shifted sideways 30–220px in bursts; 6–12 macroblocks 40–160px wide and 40–130px tall, each a copy of another region or a flat `#00ffd0`, `#ff2bd6` or `#ffffff`; red and cyan channel copies 6–12px apart on 3 frames. Lockup: 168px crescent mark, Vanta at 150px weight 700, See every threat. at 48px |
| Sync | Bands re-roll every 3 frames in bursts 2 and 4 and every 2 frames in bursts 1 and 3, while blocks re-roll every 2 frames, so the two layouts rarely change together. The three channel-offset frames (3.17s, 3.57s, 3.93s) fall in the middle of bursts 2, 3 and 4. The panel is readable between bursts, which makes each burst a separate hit. The black frame at 3.73s follows burst 3 directly. Three thin bars flash at 4.8s in the black, just before the lockup starts to arrive. The lockup settles at 6.83s and leaves 3.17s of stillness |
| Style | Radial background `#0b0d12` to `#030305`, one accent green `#2ee6a6`, glitch colours `#00ffd0`, `#ff2bd6` and white used only inside the glitch; Inter in weights 400–700, tagline `#9aa1b2`; a static grain layer at 10% opacity; everything drawn on canvas with no CSS filters |

## Why it works

The break-up is built from two things a viewer reads as damaged video: horizontal slices that jump sideways in hard steps, and rectangular blocks that show a copy of another region or a flat wrong colour. The panel is rendered into an offscreen canvas, then recomposed every frame from a seeded random generator keyed on the frame index, so the same frame always breaks the same way and every render matches. Slice and block layouts re-roll every 2–3 frames with no easing between them, which is how a digital fault looks. Intensity comes in four short bursts of 2–6 frames with clean frames between them, so the picture keeps recovering and the viewer reads each burst as a separate hit. Channel offset appears on only 3 frames, which keeps this film clearly apart from a smooth RGB split: slices and blocks carry the effect. Two short frame holds and one black frame add the stutter of a dropped signal. The panel then breaks apart completely and the screen goes black for about 0.4s. The lockup glitches in through the same slices and blocks at falling intensity, so the end of the effect is the arrival of the brand. The lockup lands clean at 6.83s and holds completely still to the end. There is one accent colour, green #2ee6a6; the cyan, magenta and white blocks appear only inside the glitch.

## Prompt

> Build a 10-second, 1920x1080, 30 fps dark film called Glitch Out for a fictional product, Vanta (a security monitoring tool). Draw everything on one canvas, redrawn from one paused GSAP timeline in an onUpdate, so every frame is repeatable. Take frame = floor(t × 30) and use a seeded PRNG (mulberry32) keyed on the frame index for all randomness; never Math.random or the clock. Background: radial gradient from #0b0d12 in the centre to #030305 at the edges, Inter font, accent green #2ee6a6, plus a static grain layer at 10% opacity. Render the scene into an offscreen canvas first (the source), then compose each visible frame from it.
>
> Scene A (0–3.0s): a centred dark card, 1240x700px, corner radius 22, at x 340–1580, y 190–890. Header: a crescent mark and Threat monitor at 44px, Last 60 min at 28px on the right. Status row: a 32px green dot with a pulsing ring and All systems normal at 34px. A live line chart that draws left to right over 0.5–2.8s with a 4px green line, a soft area fill and a glowing head dot. Three tiles with numbers at 56px and labels at 28px: 2.41M Events scanned (counting up from 2.38M), 0 Open threats, 99.99% Uptime. The card fades in and scales 0.965→1 over 0–0.9s with power3.out.
>
> Glitch composer: cut the source into 14–22 horizontal bands of 8–90px over y 180–900. On a glitch frame, shift a share of the bands sideways by 30–220px in hard steps with no easing. Then stamp 6–12 macroblocks 40–160px wide on top: half show a copy of another region of the source, the rest are flat #00ffd0, #ff2bd6 or #ffffff. Re-roll the band layout every 2–3 frames and the blocks every 2 frames. Channel offset (a red copy and a cyan copy 6–12px apart, added together on black) appears on exactly three frames: 95, 107 and 118. Slices and blocks carry the effect, so keep the channel offset to those frames.
>
> Burst schedule (frame numbers at 30 fps): 91–92 mild, 94–99, 106–111 and 116–121, each followed by clean frames. Repeat frame 99 for frames 100–102 and frame 121 for 122–123. Frame 112 is fully black. Panel break-up, frames 125–135: every band shifts further each frame (from about 40px to over 2,000px), bands drop out progressively, 12 blocks and then 6, and frame 135 shows only the background. Frames 136–146 stay black; at frame 144 draw three thin white and cyan bars 6–14px tall.
>
> Lockup (frames 147–204, 4.9–6.83s): draw the lockup into the source as a 168px crescent mark with a small light inside the cut, Vanta at 150px weight 700 with −4.5px tracking, and See every threat. at 48px in #9aa1b2 below. Glitch it in with the same composer over bands on y 320–780 (8–60px tall): intensity = (1 − progress)^1.3, the share of visible bands rises from 10% to 100% over the first 62% of the glitch, block count = round(12 × intensity). From frame 205 draw the lockup plain and keep it completely still until 10s: no jitter, no grain change, nothing animating on it.

## Often confused with

- [Chromatic Aberration Text Effect](./chromatic-aberration-text-effect.md): Chromatic Aberration Text stretches a few letters with a smooth RGB split and snaps them back; Glitch Effect cuts a whole interface into sliding bands and stamped blocks, and uses channel offset on only 3 frames.
- [Pixel Transition](./pixel-transition.md): Pixel Transition flips an orderly grid of squares from one clean scene to the next; Glitch Effect corrupts one picture with random slices and blocks in short bursts, then breaks it down to black.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/glitch-out/hyperframes.json (318 B)
- https://motionboard.app/source/glitch-out/index.html (17.6 KB)
- https://motionboard.app/source/glitch-out/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "glitch-out/hyperframes.json" "https://motionboard.app/source/glitch-out/hyperframes.json"
curl -fsSL --create-dirs -o "glitch-out/index.html" "https://motionboard.app/source/glitch-out/index.html"
curl -fsSL --create-dirs -o "glitch-out/package.json" "https://motionboard.app/source/glitch-out/package.json"
```

Read `glitch-out/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
