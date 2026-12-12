# Shooting Star Animation

Motionboard shot name: Comet Through Keywords

On blue-black, a bright point with a long trail travels a curved path and lights the words see, hear, understand and create as it passes. It then streaks diagonally across the frame and bursts into the Orbit mark, which settles into the wordmark and tagline.

- Position in a launch film: Ending
- Slug: shooting-star-animation
- Preview video: https://media.motionboard.app/shooting-star.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/shooting-star-animation/
- Film length: 11s, 1920x1080
- Original reference: Gemini 3 (YouTube, 0:05) https://www.youtube.com/watch?v=98DcoXwGX6I&t=5s
- Original reference: Gemini 3 (YouTube, 1:40) https://www.youtube.com/watch?v=98DcoXwGX6I&t=100s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `shooting-star`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A point of light with a long trail passes each keyword and lights it up
- The light shoots across the frame as a shooting star and bursts into the logo
- Four words light up one by one along a curved path, then the product mark appears

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Keywords fade in dim 0.25–1.5s (0.7s each, 0.18s apart); the point enters from the left edge at about 0.6s; it passes under see at 1.8s, hear at 3.1s, understand at 4.45s and create at 5.7s; each word lights 0.3s before its pass over 0.4s; the words fade out 6.05–6.7s; the point leaves the frame at the lower left and returns as the streak at 6.4s; burst at 6.9s (0.5s streak); mark resolves 6.92–7.82s; wordmark at 7.4s (0.8s); tagline at 7.85s (0.7s); the satellite settles at 8.8s and the lockup holds to the end (2.2s) |
| Easing | Point speed is a cubic Hermite curve through timed knots (500 px/s on entry, about 650–1,250 px/s at the words, 2,000 px/s at the start of the streak, 4,300 px/s at the burst); word light-up power2.out; word scale pulse power2.out then power2.inOut; burst bloom, ring and mark expo.out; satellite power3.out; words leave power2.in |
| Camera | Locked frame, no push or pan; the only constant motion is a dot lattice drifting 7px per second and twinkling stars |
| Subject | A point with a trail drawn on a 1920x1080 canvas from the last 96 positions of a path computed from timeline time; the path is a centripetal Catmull-Rom curve through 21 control points that loops clockwise under see (500,392), hear (1420,368), understand (1280,880) and create (560,905), swings out of the frame at the lower left and ends in a straight line to the burst point (960,395). Trail span 0.55s on the tour and 0.3s on the streak; the core is 5.5px wide at the head on the tour and 8.5px on the streak, tapering to 0, in a white-to-blue fill with shadowBlur 12; the head dot has radius 11px (14px on the streak) with a soft radial glow of radius 56px (84px). The four words are Inter 600 at 124px with letter-spacing -0.04em, placed at (500,300), (1420,270), (1280,780) and (560,800); a node dot and a pulse ring mark each pass, and a thin guide line shows the path travelled. The burst is a bloom up to 490px, a shock ring up to 810px and 120 seeded particles. The mark is a 40px-radius planet core with a 96x34 ring tilted -24° and a satellite; the wordmark Orbit is Inter 700 at 164px and the tagline is Inter 500 at 38px |
| Sync | A word lights 0.3s before the point passes under it, reaches full white as the point crosses it, and keeps its glow until the words leave together; all four words are lit at the poster frame, 5.96s; the words are gone before the point re-enters; the mark appears 0.02s after the burst starts, inside the bloom, and the burst particles end before the lockup is complete |
| Style | Blue-black `#05070e` with a faint blue radial glow, one accent `#6aa9ff`; unlit words `rgba(150,170,210,0.36)`, lit words white with a blue glow; 170 seeded stars, 64px dot lattice at 55% opacity, grain at 7% opacity and a vignette |

## Why it works

A single bright point is the easiest thing for the eye to follow, so the path decides the reading order: see, hear, understand, create, in a clockwise loop. The point passes about 90px below each word's centre and never crosses the letters, so they stay readable while the word lights up, and a word that has been lit stays lit, which turns four separate words into one list by the time the point leaves. The trail length follows the speed of the point, so it is short and calm on the tour and long on the streak without any extra animation. The streak starts from a hairpin outside the frame, so the point never jumps between positions, and it ends exactly at the burst point where the mark resolves, so the logo reads as the place the light was heading. The burst is a soft bloom and a thin ring with a few particles, kept low enough that the mark and the wordmark stay legible. The whole film is on blue-black with one accent, #6aa9ff.

## Prompt

> Build an 11-second, 1920x1080, 30 fps product film called Comet Through Keywords for a fictional product, Orbit (a multimodal AI model). Use one HTML file with one paused GSAP 3.14.2 timeline, Inter for all text, and one canvas 2D layer redrawn from timeline time in an onUpdate (no requestAnimationFrame, no Date, no Math.random; use a seeded mulberry32 for stars, embers and burst particles). The frame is blue-black #05070e with a faint blue radial glow, a 64px dot lattice at 55% opacity that drifts 7px per second, 170 twinkling stars, grain at 7% opacity and a vignette. The only accent is blue #6aa9ff.
>
> Place four keywords in Inter 600, 124px, letter-spacing -0.04em, colour rgba(150,170,210,0.36): see at (500,300), hear at (1420,270), understand at (1280,780), create at (560,800). They fade in at 0.25s, 0.7s each, 0.18s apart. Define a path as a centripetal Catmull-Rom curve through control points: start (-180,640), (140,540), under see (500,392), (960,480), under hear (1420,368), (1780,470), (1810,690), (1700,850), under understand (1280,880), (930,960), under create (560,905), then a hairpin out of the frame (250,960), (-40,1020), (-230,1110), (-320,1220), (-270,1320), (-110,1300) and a straight line to the burst point (960,395). Sample the path into arc length and drive the point with a cubic Hermite speed curve through timed knots: 0.4s start at 500 px/s, 1.8s under see, 3.1s under hear, 4.45s under understand, 5.7s under create (tangents from neighbouring segment speeds), 6.4s at the start of the straight line at 2,000 px/s, 6.9s at the burst point at 4,300 px/s.
>
> Draw the trail from the last 96 positions of the point at times t minus 0.55s down to t (0.3s on the streak), as quads that taper from 5.5px at the head to 0 (8.5px on the streak), opaque white fading to blue (92,142,255), with shadowBlur 12 for the narrow glow; never use additive blending. The head is a white dot of radius 11px (14px on the streak) over a radial glow of radius 56px (84px) at low alpha. Add a thin guide line of the path travelled so far (22% opacity), a node dot and a 0.9s pulse ring at each pass point, and 90 small embers shed along the path.
>
> Each word lights 0.3s before the point passes under it: tween colour to white and text-shadow to a 40px blue glow over 0.4s (power2.out), with a scale pulse to 1.07 and back. At 6.05s the words fade out together over 0.5s with a small lift. The point leaves the frame at the lower left, returns at about 6.5s as a long diagonal streak up to the centre, and bursts at 6.9s: a soft radial bloom up to 490px that decays over 0.9s, a thin shock ring up to 810px and 120 seeded particles with short tails. The mark resolves out of the burst from 6.92s: a 40px-radius planet core with a 96x34 ring tilted -24° (the back half behind the core, the front half over it) and a small satellite that orbits once and settles by 8.8s; scale 0.5 to 1 and blur 18px to 0 over 0.9s with expo.out. Then the wordmark Orbit (Inter 700, 164px) at 7.4s and the tagline Every input. One model. (Inter 500, 38px) at 7.85s, each rising with expo.out. Nothing overlaps the words, and the lockup holds still to 11s.

## Often confused with

- [Lens Flare Effect](./lens-flare-effect.md): Lens Flare Effect sweeps one thin streak across a product with ghost rings opposite the source; here a point with a trail travels a curved path past four keywords and the streak ends in a logo.
- [Converging Logo Reveal](./converge-logo-reveal.md): Converging Logo Reveal gathers many elements into the mark; here a single point of light carries the eye past four words and the burst at the end becomes the mark.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/shooting-star/hyperframes.json (353 B)
- https://motionboard.app/source/shooting-star/index.html (21.8 KB)
- https://motionboard.app/source/shooting-star/package.json (302 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "shooting-star/hyperframes.json" "https://motionboard.app/source/shooting-star/hyperframes.json"
curl -fsSL --create-dirs -o "shooting-star/index.html" "https://motionboard.app/source/shooting-star/index.html"
curl -fsSL --create-dirs -o "shooting-star/package.json" "https://motionboard.app/source/shooting-star/package.json"
```

Read `shooting-star/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
