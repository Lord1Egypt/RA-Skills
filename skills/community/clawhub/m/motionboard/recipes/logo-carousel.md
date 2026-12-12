# Logo Carousel

A headline, Connects to the tools you already use., sits above two rows of white integration cards that rise in one by one. Then row 1 scrolls left and row 2 scrolls right at constant speed with soft fades at the edges, before the Hatch lockup.

- Position in a launch film: Transitions
- Slug: logo-carousel
- Preview video: https://media.motionboard.app/logo-marquee.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/logo-carousel/
- Film length: 11s, 1920x1080
- Original reference: Notion AI (YouTube, 0:09) https://www.youtube.com/watch?v=S92KX8-Hmlc&t=9s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `logo-marquee`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Two rows of integration logos slide past in opposite directions
- A row of app logos that scrolls forever like on a website
- The logos pop in one by one, then the whole wall starts moving

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Headline line 1 rises 0.25–1.1s and line 2 0.4–1.25s; the 13 visible cards rise and fade in 1.2–2.7s, one every 0.06s with the rows alternating (0.7s each); scroll ramps up 2.7–3.3s and runs at constant speed 3.3–7.6s; headline fades out 7.0–7.55s and rows 7.0–7.6s; lockup mark 7.75s, wordmark 7.9s, tagline 8.1s, settled by 8.8s and held still to 11s |
| Easing | Headline and card rise use power3.out; scroll ramp uses power1.in over 0.6s and then none (linear) at 140px/s; exits use power2.in; lockup mark scale and wordmark slide use expo.out, mark fade power2.out, tagline power3.out |
| Camera | Locked camera, flat frontal view, no zoom. All motion is in the two rows: row 1 moves left, row 2 moves right, 140px/s each, 4.3s of constant speed plus a 0.6s ramp, about 640px of travel |
| Subject | Headline Connects to the tools / you already use. at 100px, weight 750, line height 110px, centred; two rows of white cards 260x110px with 24px corners and a 48px mark plus a 30px name (weight 650), 24px gap, 284px pitch, row 1 at y 570 and row 2 at y 708, first card at x 120 and row 2 shifted 142px; six cards per row (Northwind, Lumio, Parcel, Corvid, Fennel, Basalt / Quill, Tandem, Ferro, Mosaic, Kite, Ledgerly), each set repeated 4 times and wrapped by 1704px; 150px edge fades; lockup 140px mark, Hatch at 176px, tagline 48px |
| Sync | Cards land in an interleaved order, row 1 then row 2, 0.06s apart, so the wall fills like a wave; scroll starts only after the last visible card has settled at 2.7s; the headline leaves 0.05s before the rows, the rows leave before the mark appears at 7.75s, so the lockup never overlaps the scroll |
| Style | Paper background `#eceef1`, ink `#14161c`, one accent orange `#ff5a1f` used for the headline pair and the Hatch mark; white cards with a 1px `#e1e4ea` border and a soft two-layer shadow; Inter throughout; a light radial vignette; no grain |

## Why it works

Two rows moving in opposite directions at the same constant speed give the eye a reference and a contrast at once: row 1 goes left, row 2 goes right, and both stay linear so the motion reads as a machine running. The wall appears before it moves. The cards stagger in 0.06s apart and settle for a beat while the viewer reads the first names, and only then does the scroll start, so the two beats stay separate in a contact sheet. The loop is seamless because each row is the same six cards repeated four times and the position wraps by exactly one set width, 1704px, so the frame after the wrap is identical to the frame before it. Row 2 sits half a card off row 1, which keeps the two rows from lining up into a grid. Soft paper-coloured fades at both edges let cards enter and leave without a hard cut. The headline sits above the rows with a single accent word pair, already use., in orange #ff5a1f, and the rows and headline clear before the Hatch lockup so the scroll can be cut out on its own. All twelve marks are invented geometric shapes with invented names.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Logo Carousel for a fictional product, Hatch (a workflow automation tool). Background paper #eceef1, text ink #14161c, secondary text #5a6070, one accent orange #ff5a1f, font Inter. Use HTML and one paused GSAP timeline; no CSS animations and no random numbers. Headline: two lines, Connects to the tools / you already use., 100px, weight 750, line height 110px, letter spacing -0.042em, centred at y 236 and 346, with already use. in the accent colour. Cards: white, 260x110px, 24px corners, 1px #e1e4ea border, shadow 0 1px 2px rgba(20,24,40,.06) plus 0 12px 28px rgba(20,24,40,.08); each holds a 48px invented geometric mark (inline SVG) and a 30px name, weight 650, 14px gap. Row 1: Northwind, Lumio, Parcel, Corvid, Fennel, Basalt. Row 2: Quill, Tandem, Ferro, Mosaic, Kite, Ledgerly. Never use real brand names or logos. Pitch 284px (260 card + 24 gap), so one set of six is W = 1704px; row 1 sits at y 570 and row 2 at y 708, the first card at x 120, and row 2 is shifted 142px. Build each row as 4 copies of its six cards inside one row element, so the row covers the frame at every offset. Timeline: headline line 1 rises from 46px below and fades in 0.25–1.1s, line 2 0.4–1.25s (power3.out). Cards start with opacity 0 in CSS and 48px below; from 1.2s they rise to y 0 and fade in over 0.7s (power3.out), ordered left to right by their position on screen, one card every 0.12s in each row with row 2 delayed another 0.06s, so the two rows interleave 0.06s apart; hidden copies off screen use the same tween. Then the scroll: use a proxy value s. Ramp s from 0 to 42 over 2.7–3.3s with power1.in, then from 42 to 42 + 140 x 4.3 over 3.3–7.6s with ease none, so the speed is a constant 140px/s. On every update set row 1 x = 120 - W + wrap(-s) and row 2 x = 120 - W + wrap(-142 + s), where wrap(v) = ((v mod W) + W) mod W - W, so row 1 moves left, row 2 moves right and the loop is seamless. Add 150px edge fades on both sides: gradients from #eceef1 (solid for the first 22%) to transparent, drawn above the rows. Clear the scene: headline lines fade and rise -30px over 0.5s with power2.in from 7.0s and 7.05s, rows fade over 0.5s from 7.0s and 7.1s. Lockup after the clear: a 140px rounded-square mark (34/132 corner ratio) in an orange gradient #ff7d42 to #ff4a12 with three white diagonal hatch strokes, 12px wide with round caps; Hatch at 176px, weight 750, letter spacing -0.055em; and the tagline Every tool, one flow. at 48px, weight 500, #5a6070. The mark scales 0.7 to 1 (expo.out, 0.8s) and fades in from 7.75s, the wordmark slides in from 36px left from 7.9s (expo.out, 0.8s), the tagline rises 22px and fades in from 8.1s (power3.out, 0.7s). Everything is settled by 8.8s and holds completely still until 11s. Add a light radial vignette on top and no film grain. Set every initial hidden state in CSS, give every tween explicit end values, and do not put a CSS transform on an element GSAP animates.

## Often confused with

- [Showcase Wall](./showcase-wall.md): Showcase Wall drifts one wall of cards diagonally and pushes into a single card; in Logo Carousel two rows of small logo cards scroll in opposite directions at constant speed and no card is singled out.
- [Prompt Carousel](./prompt-carousel.md): Prompt Carousel scrolls a list of typed prompts vertically inside an input box; in Logo Carousel the items are integration logos, they scroll sideways in two rows and they loop with no typing.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/logo-marquee/hyperframes.json (318 B)
- https://motionboard.app/source/logo-marquee/index.html (12.1 KB)
- https://motionboard.app/source/logo-marquee/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "logo-marquee/hyperframes.json" "https://motionboard.app/source/logo-marquee/hyperframes.json"
curl -fsSL --create-dirs -o "logo-marquee/index.html" "https://motionboard.app/source/logo-marquee/index.html"
curl -fsSL --create-dirs -o "logo-marquee/package.json" "https://motionboard.app/source/logo-marquee/package.json"
```

Read `logo-marquee/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
