# Dashboard Animation

Motionboard shot name: Bento Assemble

Seven dashboard cards drift in a slow orbit around a Loading analytics… label, then fly one after another into a bento grid. Numbers count up, a line chart draws, bars grow and a donut sweeps, and the grid clears for the Plinth lockup.

- Position in a launch film: Features
- Slug: dashboard-animation
- Preview video: https://media.motionboard.app/bento-assemble.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/dashboard-animation/
- Film length: 11s, 1920x1080
- Original reference: Lovable (YouTube, 0:05) https://www.youtube.com/watch?v=EOxxULOG8SI&t=5s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `bento-assemble`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Dashboard cards float around a loading label, then snap into a grid
- The cards fly into place one after another and the numbers count up
- A bento layout assembles itself from loose widgets

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Label fades in 0.15–0.65s; cards fade in 0.04–1.22s, staggered; orbit runs 0–3.7s at 22° per second; label fades out 2.95–3.4s; cards leave the orbit at 3.0s (line chart), 3.12s (active users), 3.24s (retention), 3.36s (signups), 3.48s (regions), 3.6s (events table) and 3.72s (conversion), each flight 1.15s, last landing at 4.87s; line chart number 4.45–5.9s and line 4.5–5.95s; active users 4.6–5.9s; retention 4.75–6.0s; signup bars 4.8–6.06s (0.06s apart, 0.9s each); regions 4.95–6.1s; events table 5.0–6.15s; conversion 5.1–6.2s; Dec · 24.3k tag 5.9–6.2s; fully readable 6.2–7.65s; grid scales to 0.9 and fades 7.65–8.15s; mark 8.15–8.65s, wordmark 8.2–8.7s, tagline 8.27–8.77s; lockup holds still to 11s |
| Easing | Each flight is power3.inOut over the first 86% with a 2.2% overshoot of the travel that settles on a smoothstep; counts, donut sweep, signup bars, region bars and table values use power3.out; line draws and the segmented bar use power2.inOut; map hotspots use back.out(2); label fade in power2.out and out power2.in; grid exit power3.inOut; lockup expo.out; the 1.2% push-in is linear (none); the spinner turns linearly at 330° per second |
| Camera | Locked camera. During the fill the whole grid scales linearly from 1 to 1.012 over 4.9–7.65s. The orbit is an ellipse around (960, 540) with radii 700x330 times a per-card factor of 0.9–1.05, advancing 22° per second, with a 12px vertical bob, a 6px horizontal bob, a tilt of 2–5° swinging 2.2°, and a 2.5% scale breathing |
| Subject | Seven white cards with 24px corners on a 1600x880 grid at (160, 100) with 12px gaps: active users 391x270, line chart 794x578 (two columns, two rows), retention 391x270, signups 391x296, regions 391x598 (two rows), events table 794x290, conversion 391x290. Orbit depth scales: line chart 0.6, events table 0.62, regions 0.65, conversion 0.75, signups 0.78, active users 0.8, retention 0.85; larger scale sits in front. Titles and table text 28px, axis labels 22px, key numbers 92px (24,318 and 4.8%), 96px (+18.4%) and 76px (68%); a 150px donut at 18px stroke; a 12-point line with a soft area fill and a 9px head dot; a dot-matrix map with 4.4px dots on a 6.5px pitch and eight accent hotspots; label Loading analytics… at 44px with a 44px spinner |
| Sync | A card starts to count about 0.3s after it lands (line chart lands 4.15s and counts at 4.45s; conversion lands 4.87s and counts at 5.1s); the number and the chart of one card finish together (line chart 5.9s and 5.95s); the label starts to fade at 2.95s, just before the first flight at 3.0s; the map hotspots start to pulse at 5.9s, after the dashboard is complete, so the hold is not frozen; the grid leaves at 7.65s and the mark enters at 8.15s, after the grid is gone |
| Style | Background `#eceef1` with a static 40px dot grid at 7.5% ink, one accent indigo `#4f46e5` with tints `#cfd2f7` and `#a5a9f0`, ink `#14161a`; cards `#ffffff` with a 1px `#e1e4ea` hairline and a soft blue-grey shadow; Inter with tabular numerals, weights 500–700; a vignette reaching 7% at the edges and no film grain |

## Why it works

The film has two states of the same seven cards, loose and assembled, and the move between them is the whole shot. While the cards orbit a Loading analytics… label, they already show their titles, axes, row names and a dotted last-year line, so the viewer sees a real dashboard taken apart. Each card leaves the orbit by blending its live orbit position, tilt and scale into its grid slot, so nothing stops or jumps at the start of a flight, and the staggered starts (the large line chart first, then one card every 0.12s) make the grid assemble as a sequence the eye can follow. A 2.2% overshoot at the end of each flight gives the cards a landing. The values wait until a card has landed: each card begins to fill about 0.3s after it lands, so the viewer never reads a number on a moving card. Numbers count, lines draw left to right, bars grow, the donut sweeps and the map lights up, all inside 4.45–6.2s, and the finished dashboard holds for 1.45s before it clears. The large line chart spans two columns and two rows and carries the biggest number, so the grid has one anchor. There is one accent colour, indigo #4f46e5, on white cards over light grey.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Bento Assemble for a fictional product, Plinth (a product analytics tool). Background #eceef1 with a static 40px dot grid at 7.5% ink, one accent #4f46e5, font Inter with tabular numerals, a faint vignette and no film grain. Make seven white dashboard cards (24px radius, 1px #e1e4ea hairline, soft shadow), each with real content, and put all state in one render(t) function driven by one linear proxy tween from 0 to 11s, with no CSS animations and no randomness. Cards: Active users 391x270 (24,318 at 92px, +12.4% vs May, a three-segment bar); Weekly active users 794x578 (+18.4% at 96px, a smooth 12-month line with a soft area fill, a dotted grey last-year line, axis labels and a dark Dec · 24.3k tag); Retention 391x270 (68% at 76px beside a 150px donut); Signups by day 391x296 (seven bars, Thursday 1,284 in accent); Sessions by region 391x598 (a dot-matrix world map with eight accent hotspots and four bars: North America 41%, Europe 27%, Asia Pacific 21%, Latin America 11%); Top events 794x290 (three rows with a count, a usage bar and a change); Conversion rate 391x290 (4.8% at 92px, +0.6 pts, a sparkline). Titles and table text 28px, axis labels 22px. Until 3s the cards orbit a centred label, a 44px spinner and Loading analytics… at 44px: each card sits on an ellipse around (960, 540) with radii 700x330 times its own factor (0.9–1.05), advancing 22° per second, with a 12px vertical and 6px horizontal bob, a small tilt and a depth scale of 0.6–0.85 with bigger scales in front. In the orbit the cards show titles, axes, row names and zero values only. Cards fade in staggered from 0.04s over 0.7s, the label fades in 0.15–0.65s and out 2.95–3.4s. From 3.0s the cards snap into a 1600x880 bento grid at (160, 100) with 12px gaps; the line chart spans two columns and two rows, the regions card two rows, the events table two columns. Start flights at 3.0s (line chart), then every 0.12s: active users, retention, signups, regions, events table, conversion. Each flight lasts 1.15s: blend position, tilt and scale from the live orbit state to the slot, with power3.inOut over the first 86% of the flight, an overshoot of 2.2% of the travel and a smoothstep settle. About 0.3s after each card lands it fills, from 4.45s on: numbers count up with power3.out, lines draw left to right with power2.inOut and a head dot, signup bars grow 0.06s apart, the donut sweeps to 68%, map hotspots pop in with back.out(2) and pulse after 5.9s, table bars fill. Everything is complete by 6.2s and holds 1.45s while the grid pushes in linearly from scale 1 to 1.012 over 4.9–7.65s. At 7.65s scale the grid to 0.9 and fade it out over 0.5s with power3.inOut. Then bring in the lockup with expo.out from 8.15s: a 150px indigo mark (a small white block on a wide white base), Plinth at 164px and Know what moved. at 48px with moved. in the accent, settled by 8.8s and still until 11s.

## Often confused with

- [Skeleton Loading Animation](./skeleton-loading-animation.md): Skeleton Loading Animation keeps one dashboard in place and swaps its values for grey blocks and back after a refresh; Dashboard Animation assembles the dashboard from separate cards that fly in from an orbit.
- [Count Up Animation](./count-up-animation.md): Count Up Animation puts the focus on a few large numbers rolling to a target; in Dashboard Animation the numbers are one part of seven cards that also move into a grid and draw charts.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/bento-assemble/hyperframes.json (318 B)
- https://motionboard.app/source/bento-assemble/index.html (27.1 KB)
- https://motionboard.app/source/bento-assemble/package.json (303 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "bento-assemble/hyperframes.json" "https://motionboard.app/source/bento-assemble/hyperframes.json"
curl -fsSL --create-dirs -o "bento-assemble/index.html" "https://motionboard.app/source/bento-assemble/index.html"
curl -fsSL --create-dirs -o "bento-assemble/package.json" "https://motionboard.app/source/bento-assemble/package.json"
```

Read `bento-assemble/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
