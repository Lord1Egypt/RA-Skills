# Whiteboard Animation

Motionboard shot name: Whiteboard Sketch

A marker pen draws a lightbulb on a clean whiteboard and writes Idea under it, then an arrow, a checklist with blue ticks and Plan, then an arrow, a rocket and Ship with a red circle around it. The sketch shrinks to the top and the pen writes the Ferry mark, the wordmark and a typed tagline.

- Position in a launch film: Features
- Slug: whiteboard-animation
- Preview video: https://media.motionboard.app/whiteboard-sketch.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/whiteboard-animation/
- Film length: 11s, 1920x1080
- Original reference: Claude Fable 5.1 (YouTube, 0:14) https://www.youtube.com/watch?v=ROF2Nv_KjOM&t=14s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `whiteboard-sketch`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A marker draws a lightbulb, a checklist and a rocket, and writes the words under them by hand
- The pen follows each line as it draws, lifts between strokes, and a red circle goes around the rocket
- The finished sketch shrinks to the top and the same pen writes the product name

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Pen enters 0–0.4s; lightbulb 0.4–1.5s, Idea 1.5–2.0s; arrow 2.2–2.4s; checklist 2.5–3.6s with blue ticks 3.35–3.6s; Plan 3.7–4.15s; arrow 4.3–4.55s; rocket 4.6–5.3s; Ship 5.4–5.85s; red circle 6.0–6.3s; diagram shrinks 6.55–7.2s; mark 6.95–7.4s; Ferry 7.5–8.3s; tagline types 8.22–8.68s; pen leaves 8.3–8.72s; lockup holds still from 8.75s to the end |
| Easing | Strokes draw with power1.inOut on a stroke-dashoffset from 1 to 0; pen entry power2.out, pen travel between strokes power2.inOut with a lift of up to 70px, pen exit power2.in; the diagram shrink uses power3.inOut over 0.65s |
| Camera | Locked camera on a static whiteboard. The only camera-like move is the finished diagram scaling to 0.6 and moving up 202px around (960, 462) at 6.55–7.2s |
| Subject | Three doodles at x = 420, 960 and 1500: a lightbulb (glass, threaded base, filament, 3 rays), a checklist (clip, 3 box-and-line rows, 3 blue ticks) and a rocket (body, window, 2 fins, flame), joined by two arrows at y ≈ 410; Idea, Plan and Ship are written as stroke paths with a 104px ascender and a 56px x-height on a baseline at y = 770; a red circle surrounds the rocket; marker pen 262px long tilted −34°, with a black tip, white barrel and cap in the current ink colour; lockup: a circle mark of radius 70 with a sail and hull, Ferry at 155px cap height (baseline y = 720, 11px strokes) and the tagline Plans your team can follow. at 44px |
| Sync | The pen tip is placed on the end of the line being drawn on every frame, so the stroke and the pen move together; the pen's colour changes to blue for the ticks and red for the circle; the diagram has finished drawing at 6.3s and starts to shrink 0.25s later; the mark starts after the diagram has moved up, and the tagline starts typing 0.08s before the last stroke of Ferry finishes drawing |
| Style | Whiteboard `#f3f4f5` with a soft diagonal sheen, faint smudges, light grain and a vignette; 18px aluminium frame and a 34px marker tray at the bottom; ink `#17171c`, blue `#1f5fe0`, red `#e32b21`; marker strokes 8px (11px for Ferry) with round caps and joins; rough edges from an SVG turbulence filter (baseFrequency 0.035, 2 octaves) with a 3.2px displacement; Inter 500 for the tagline |

## Why it works

Every line is a marker stroke that draws itself along its own path, with the pen tip riding the end of the line, so the viewer sees a person explaining an idea as the diagram grows. The words Idea, Plan and Ship are stroke paths too, written letter by letter, which is what makes the board read as handwriting. The three doodles are laid out left to right in the order of the story: a lightbulb, a checklist and a rocket, joined by two arrows, and each one finishes before the next starts, so there is always exactly one thing being drawn. The ink is black, with blue ticks on the checklist and a single red circle around the rocket, so colour only appears where something is checked or emphasised. The pen lifts between strokes, travels in a short arc and sets down again, which keeps the drawing believable. At the end the finished diagram shrinks to 0.6 and moves up, and the same pen writes the mark and the wordmark Ferry below it, so the lockup is made in the same hand as the explanation. The wordmark and the typed tagline settle by 8.7s and hold still.

## Prompt

> Build an 11-second, 1920x1080, 30 fps whiteboard animation called Whiteboard Sketch for a fictional product, Ferry (a team planning tool). Use one HTML file with a single paused GSAP 3 timeline, an SVG for the ink and no CSS animations. The background is a clean whiteboard #f3f4f5 with a soft diagonal sheen, faint smudges, light grain, an 18px aluminium frame at the edges and a 34px marker tray along the bottom. Draw every line as an SVG path with pathLength=1, stroke-dasharray 1 1 and a stroke-dashoffset that runs from 1 to 0, with round caps and joins, 8px wide, ink #17171c. Keep each path at opacity 0 until its start time, because a round cap leaves a dot at full offset. Apply an SVG filter (feTurbulence baseFrequency 0.035, 2 octaves, then feDisplacementMap scale 3.2) to the ink group so the edges look rough. Make the paths slightly wobbly and hand drawn. Write all state in one render(t) function called from the onUpdate of a linear proxy tween over 0–11s, and compute everything from the timeline time with no Math.random, Date or requestAnimationFrame. Store the strokes as a list of [path, width, colour, duration, gap before] and fit the list to a time window by scaling durations and gaps together. Diagram strokes run 0.4–6.3s with power1.inOut, in three beats: a lightbulb at x = 420 (glass, threaded base, filament, 3 rays) with the word Idea; an arrow, then a checklist at x = 960 (clip, three box-and-line rows, three ticks in blue #1f5fe0) with the word Plan; an arrow, then a rocket at x = 1500 (body, window, two fins, flame) with the word Ship, and last a red #e32b21 marker circle around the rocket. Write the words as handwriting built from stroke paths, letter by letter, never a font: ascender 104px, x-height 56px, baseline y = 770, centred under each doodle. Add a marker pen: an SVG about 262px long, tilted −34°, black tip, white barrel and a cap whose colour follows the current ink, with a soft drop shadow. On every frame put its tip on the end of the stroke being drawn with getPointAtLength; between strokes lift it up to 70px and move it in a short arc with power2.inOut; bring it in from the bottom right over 0–0.4s with power2.out. At 6.55–7.2s scale the finished diagram to 0.6 and move it up 202px around (960, 462) with power3.inOut, on a wrapper div. Then the same pen draws a hand-drawn mark (a circle of radius 70 with a sail and a hull) and the wordmark Ferry at 155px cap height in 11px strokes, baseline y = 720, between 6.95 and 8.3s. Type the tagline Plans your team can follow. in Inter 500 at 44px, #3a3f48, one character at a time over 8.22–8.68s, and take the pen out to the bottom right over 8.3–8.72s with power2.in. Everything stops at 8.75s and holds still to the end. Replace Ferry, the three doodles, the three words and the tagline with your own product's story.

## Often confused with

- [Signature Animation](./signature-animation.md): Signature Animation writes one handwritten word over footage; Whiteboard Animation draws a whole diagram of doodles, arrows and words on a board with a visible pen.
- [Line Drawing Logo Animation](./line-drawing-logo-animation.md): Line Drawing Logo follows a plotter pen across paper to build one logo; here a marker explains an idea in three drawings, then writes the product name.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/whiteboard-sketch/hyperframes.json (318 B)
- https://motionboard.app/source/whiteboard-sketch/index.html (18.6 KB)
- https://motionboard.app/source/whiteboard-sketch/package.json (306 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "whiteboard-sketch/hyperframes.json" "https://motionboard.app/source/whiteboard-sketch/hyperframes.json"
curl -fsSL --create-dirs -o "whiteboard-sketch/index.html" "https://motionboard.app/source/whiteboard-sketch/index.html"
curl -fsSL --create-dirs -o "whiteboard-sketch/package.json" "https://motionboard.app/source/whiteboard-sketch/package.json"
```

Read `whiteboard-sketch/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
