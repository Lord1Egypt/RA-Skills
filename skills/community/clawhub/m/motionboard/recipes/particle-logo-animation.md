# Particle Logo Animation

Motionboard shot name: Particle Sphere

On black, a sphere of fine blue and violet particles swirls and tightens, then condenses and flows in spirals into a four-point star mark. The particles cross-fade into a crisp vector mark, which slides left as the name Halcyon and a tagline arrive.

- Position in a launch film: Ending
- Slug: particle-logo-animation
- Preview video: https://media.motionboard.app/particle-sphere.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/particle-logo-animation/
- Film length: 11s, 1920x1080
- Original reference: Gemini 3 (YouTube, 0:54) https://www.youtube.com/watch?v=98DcoXwGX6I&t=54s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `particle-sphere`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A sphere of fine particles swirls, then condenses into a star mark
- The particles spiral in along curved paths and the logo appears where they land
- The dots turn into a crisp vector logo, then the name fades in beside it

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. The scatter tightens into a clean sphere 0–3.5s; the sphere shrinks to 70% 3.5–4.9s; each particle leaves at 3.7–4.9s and travels for 1.25–1.5s, so the last one lands at 6.4s; core glow in 5.0–6.4s and out 7.2–8.1s; the crisp mark fades in 6.3–6.9s while the particle mark fades out 6.4–7.0s; the mark glides left 7.15–8.15s (1.0s); wordmark 8.0–8.7s; tagline 8.3–8.75s; lockup holds still from 8.75s to the end (2.25s) |
| Easing | Scatter `(1 − smoothstep)^1.2` over 0–3.5s; sphere shrink and rotation ramps smoothstep; particle flight power3.inOut; mark crossfade power1.inOut; mark move power3.inOut; wordmark expo.out; tagline power2.out; core glow power2.inOut |
| Camera | Locked frame on black with a fixed 3D view of the sphere: perspective 1500/(1500−z), yaw 0.2 × the rotation angle, tilt 0.42 rad, roll 0.22 rad. Rotation speed is 0.62 rad/s, plus up to 1.1 rad/s between 3.3 and 6.3s (peak 4.4–4.9s), then slows to 10% by 8.2s |
| Subject | 5,000 particles of 1.5–3px on a shell of radius 380px: latitude asin(1−2(i+0.5)/5000), longitude i × 2.399963 rad, 18 latitude bands at 0.3–1.2 times the rotation angle. Back-to-front brightness 0.28 to 1.0 and size follows the perspective scale; each particle is an opaque core plus a round glow of 2.3 times its size at 11% opacity. The mark is a four-point star (tips at 190px, quadratic sides through (±26, ±26)) crossing four ring arcs (radius 128px, 16px thick, 12°–78° per quadrant), scale 1.05; 4,750 particles take 80% star points and 20% ring points, sorted top to bottom. About 250 particles never join the mark: they drift out to 1.3–2.2 times the radius at 3.8–7.5s and fade to 50%. The vector mark is a 480px SVG box scaled 1.05, shrinking to 0.5 in the lockup; wordmark 150px and tagline 44px sit 48px to the right of the mark, the group centred on the frame |
| Sync | Flight starts while the sphere shrinks and spins faster (3.7s), so the pull inward and the flow are one gesture; the crisp mark starts fading in at 6.3s, while the last particles are still landing at 6.4s, so the shape never vanishes; the mark begins to move at 7.15s, after the particle mark is gone at 7.0s; the wordmark starts at 8.0s, 0.15s before the mark lands at 8.15s, with a 48px gap; the tagline finishes at 8.75s, the moment the lockup stops |
| Style | Background `#05060b`, accent gradient `#7fb0ff` to `#ad86ff` on the mark, particle palette `#688cff` `#8c6eff` `#aabeff` `#e1e8ff`; Inter 600 wordmark in `#f4f6ff`, tagline `#9aa4cf`; a faint 900px blue core glow; no grain and no additive blending |

## Why it works

A sphere of fine particles is read as one object while it spins, so when it condenses the viewer follows the whole mass moving toward the centre and sees the mark appear where the particles end up. Each latitude band turns at its own speed, which makes the sphere shear and swirl before anything else happens, and the 3D tilt with perspective makes front particles larger and brighter than back ones, so the sphere has depth with no lighting. The particles leave the sphere at staggered times and travel in clockwise spirals, so the flow reads as a vortex and the mark fills in gradually from the top down. The last step is a cross-fade from particles to a crisp vector mark in the same position and scale, which gives the film a solid logo to hold on; the glow and the particles stay opaque, so nothing blows out to white. The mark itself is a four-point star passing through gaps in a broken ring, and its centre is brighter than its tips. Only after the particle mark has faded does the mark slide left and the wordmark and tagline arrive, so the lockup never overlaps the previous scene. A few particles stay outside the mark and keep turning slowly, so the hold at the end is still but not dead.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark product film called Particle Sphere for a fictional product, Halcyon (an AI model). Background #05060b, accent gradient #7fb0ff to #ad86ff, font Inter. Draw everything on one 1920x1080 canvas 2D redrawn from timeline time: one linear proxy tween from 0 to 11 s whose onUpdate calls draw(tl.time()), plus one draw(0) at load. No requestAnimationFrame, Date or Math.random; use a seeded mulberry32 for every random value. Use 5,000 particles of 1.5–3 px, each with a fixed colour from a soft palette (#688cff, #8c6eff, #aabeff, #e1e8ff, #5aaaff, #be96ff), drawn as an opaque core plus a faint round glow (radius 2.3 times the core, 11% opacity), source-over only, never additive. Put particle i on a sphere of radius 380 px at latitude asin(1 − 2(i + 0.5)/5000) and longitude i × 2.399963 rad. Split the latitudes into 18 bands, each turning at its own speed between 0.3 and 1.2 times one shared rotation angle, so the bands slide against each other. Project in 3D: yaw 0.2 × the rotation angle, tilt 0.42 rad around X, roll 0.22 rad, perspective 1500/(1500 − z). Brightness runs from 0.28 at the back to 1.0 at the front and size follows the perspective scale. Integrate the rotation speed once into a table: 0.62 rad/s, plus up to 1.1 rad/s that ramps in over 3.3–4.4 s and out over 4.9–6.3 s, with the base slowing to 10% over 6.0–8.2 s. Beat 1 (0–3.5 s): offset every particle randomly in radius, latitude and longitude, with the offset shrinking as (1 − smoothstep(0, 3.5 s))^1.2, so a loose swirl tightens into a clean sphere; start each particle at 60% brightness and reach full over 1 s. Beat 2 (3.5–6.4 s): shrink the sphere to 70% over 3.5–4.9 s. Sample 4,750 mark targets: a four-point star with tips at 190 px on the axes and quadratic sides through control points (±26, ±26), plus four ring arcs of radius 128 px and 16 px thickness covering 12° to 78° in each quadrant, so each tip passes through a gap; 80% of the points fill the star, 20% the ring, all scaled 1.05. Sort the targets top to bottom and give them to the particles in latitude order. Each particle leaves at 3.7 s plus a random 0–1.2 s, freezes its sphere position at that moment and flies for 1.25–1.5 s with power3.inOut in polar coordinates around the frame centre: radius to the target radius, angle swept clockwise by 0 to 1.6π, so every particle spirals into place. Blend its colour to the mark gradient (white near the centre), flatten the depth to 0 and raise brightness to 0.92. About 250 particles never join: from 3.8 to 7.5 s they drift out to 1.3–2.2 times the radius, fade to 50% and keep turning slowly through the lockup. Add a 900 px soft blue radial glow behind the mark (opacity 0 to 1 over 5.0–6.4 s, back to 0 over 7.2–8.1 s). At 6.3–6.9 s fade in the crisp SVG mark, same position and scale (a 480 px box scaled 1.05: the star, the four ring arcs, a white radial core), over the particle mark, which fades out 6.4–7.0 s. Beat 3: from 7.15 s the mark moves 300 px left and 35 px up and scales to 0.5 in 1.0 s (power3.inOut); the wordmark Halcyon (Inter 600, 150 px, letter-spacing −0.03em, #f4f6ff) slides in 16 px over 0.7 s (expo.out) from 8.0 s, 48 px to the right of the mark, the pair centred on the frame; the tagline Thinks in every direction. (44 px, #9aa4cf) rises 12 px and fades in over 0.45 s from 8.3 s. The lockup is settled at 8.75 s and holds still to 11 s.

## Often confused with

- [Converging Logo Reveal](./converge-logo-reveal.md): Converge Logo Reveal gathers a few interface pieces into an icon; this film flows 5,000 particles from a rotating 3D sphere into the mark and cross-fades to a vector logo.
- [Dot Matrix Animation](./dot-matrix-animation.md): Dot Matrix Animation snaps a graphic onto a fixed dot grid; here the particles move freely in 3D, then spiral into the shape of a mark.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/particle-sphere/hyperframes.json (318 B)
- https://motionboard.app/source/particle-sphere/index.html (14.4 KB)
- https://motionboard.app/source/particle-sphere/package.json (304 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "particle-sphere/hyperframes.json" "https://motionboard.app/source/particle-sphere/hyperframes.json"
curl -fsSL --create-dirs -o "particle-sphere/index.html" "https://motionboard.app/source/particle-sphere/index.html"
curl -fsSL --create-dirs -o "particle-sphere/package.json" "https://motionboard.app/source/particle-sphere/package.json"
```

Read `particle-sphere/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
