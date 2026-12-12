# Film Grain Effect

Motionboard shot name: Old Film Burn

A desert highway at sunset with a vintage convertible, seen as old film with grain, weave, flicker, dust and a wandering scratch. The title MARLOW presents fades over the sky, a burn grows from the right edge and whites out the frame, and the Marlow lockup settles on a dark film leader.

- Position in a launch film: Ending
- Slug: film-grain-effect
- Preview video: https://media.motionboard.app/old-film.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/film-grain-effect/
- Film length: 11s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `old-film`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The photo shakes, flickers and crawls with grain like an old projector print
- A burn spot grows from the right edge until the whole frame goes white
- The name appears on a dark film leader and then everything stops moving

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s at 30fps. Push-in runs through the photo scene 0–6.3s; MARLOW fades in 0.5–1.4s, presents 1.0–1.6s, both fade out 3.3–3.9s; preset chip slides in 3.6–4.2s; scratches wander 0.2–1.1s, 1.5–2.7s, 2.0–3.0s, 3.3–4.3s and 4.1–5.15s; burn grows 5.2–6.15s; whiteout fades in 6.08–6.22s, the cut lands on white at 6.3s and the white fades 6.3–6.9s; mark 6.95–7.75s, wordmark letters from 7.2s (0.07s apart), tagline 7.75–8.35s; lockup holds still 8.35–11.0s |
| Easing | Push-in is linear (none); title, wordmark letters and tagline use power2.out; chip and mark use power3.out; title fade-out and whiteout fade-in use power2.in; white fade-out uses power2.out. Grain, weave, flicker, dust and scratches have no easing: each is recomputed every frame from a seeded PRNG keyed on Math.floor(t × 30), and the weave smooths between random points with a smoothstep every 4 frames |
| Camera | Locked frame with a slow push-in from 1.04 to 1.17 over 6.3s with a drift of −30px in x and −14px in y, transform origin at 29% 63% (toward the sun). Gate weave moves the whole picture up to ±3px in x and ±2px in y on every frame: 60% smoothed noise and 40% per-frame random. Weave stops at the cut; the leader and lockup are locked |
| Subject | Photo 1920x1080, a desert highway at sunset with a vintage convertible; MARLOW 110px serif (Playfair Display, Georgia fallback), weight 500, tracking 0.3em, cream `#f6e6c6`, top at y 214px; presents 36px italic, tracking 0.22em, between two 96px rules; preset chip 68px tall with 30px text at (110, 878); burn on a 480x270 canvas, origin (496, 104), radius 12 + 740 × s^1.55 canvas px for s from 0 to 1, built from 30 body circles and 44 small rim circles; leader `#0e0905` with 40x28px sprocket holes every 70px at y 26 and y 1026; mark 170px, Marlow 140px, tagline 44px Inter 500 |
| Sync | Dust and scratches live in the photo scene and stop at the cut, so the leader has only grain and a faint flicker. The title fades out 3.3–3.9s while the chip slides in from 3.6s; the burn reaches the chip at about 5.9s. Whiteout is full at 6.22s, so the cut at 6.3s is hidden, and the mark starts 0.65s after the cut, when the white is nearly gone. The tagline lands at 8.35s, 2.65s before the end |
| Style | Warm faded grade: photo filter `sepia(0.3) saturate(0.84) contrast(0.92) brightness(1.02)`, lifted blacks `#3b281a` in screen at 50%, warm `#ff9a40` soft-light at 36%, vignette reaching 92% black at the corners. Grain on a 384x216 canvas scaled 5x with CSS: overlay at 0.5 on the photo, screen at 0.09 on the leader. One accent amber `#e9a24a`, cream `#f6e6c6` type, tagline `#c9a874` |

## Why it works

Film looks old because no two frames match. Here every frame gets a new seeded grain pattern, a new weave offset of up to 3px, a new brightness between 0.91 and 1.05 and new dust, so a still photo behaves like film running through a projector gate. Each effect stays small and the picture stays readable: the title sits over the sky for 1.6s and the weave carries it with the picture. A faded warm grade, lifted blacks and a strong vignette take the clean digital look out of the photo before any damage is added. The ending is how real film ends. A burn spot appears at the right edge, grows with a layered rim of brown, red, orange and amber around a cream-white core, bubbles along its edge and whites out the frame. The cut to the next scene happens on the white frame, so no hard cut shows. After the white the film is a warm black leader with sprocket holes and grain. Weave, dust and scratches are gone, so the Marlow mark, name and tagline hold completely still while the grain keeps running. The accent is one warm amber, #e9a24a, with cream type, and the product appears in the shot as a small preset chip, Marlow · Roadside 200.

## Prompt

> Build an 11-second, 1920x1080, 30 fps film called Film Grain Effect for a fictional photo app, Marlow, that applies film presets. Use the user's own photo or footage as the full-frame plate (a landscape with a warm sky works best); do not generate one. Cream #f6e6c6 type, warm amber #e9a24a accent, leader colour #0e0905, Playfair Display or Georgia for the serif, Inter for UI. Put all state in one render(t) function called from the onUpdate of one linear proxy tween on a paused GSAP timeline, and key every random value on f = Math.floor(t × 30) with a seeded PRNG, never Math.random. Photo scene 0–6.3s: push the photo from scale 1.04 to 1.17 (linear) with a drift of −30px x and −14px y from transform origin 29% 63%. Wrap the photo, the grade layers and the text in one gate element and move it each frame by up to ±3px in x and ±2px in y (60% smoothed value noise with a smoothstep every 4 frames, 40% per-frame random). Set the gate's filter to brightness between 0.91 and 1.05 per frame for flicker. Grade the photo with sepia(0.3) saturate(0.84) contrast(0.92) brightness(1.02), a #3b281a layer in screen blend at 50% for lifted blacks, a #ff9a40 layer in soft-light at 36%, and a radial vignette reaching 92% dark at the corners. Draw grain on a 384x216 canvas (new pattern every frame, triangular noise of ±115 around 128) scaled 5x with CSS, blend overlay at opacity 0.5. Draw dust and hair on a 960x540 canvas scaled 2x: 5 to 12 specks per frame (80% dark, 20% cream, radius 1.5–7px), a hair curve that holds for 6 frames and appears about 60% of the time, and cream vertical scratches (alpha 0.6, 1.6px, wandering 26px, one at a time or two overlapping) during 0.2–1.1s, 1.5–2.7s, 2.0–3.0s, 3.3–4.3s and 4.1–5.15s. Text: MARLOW at 110px, tracking 0.3em, at y 214px, fades in 0.5–1.4s (power2.out, scale 0.96→1); presents at 36px italic between two 96px rules fades in 1.0–1.6s; both fade out 3.3–3.9s. A preset chip (68px tall, 30px text Marlow · Roadside 200, amber dot, dark translucent pill) slides in from the left 3.6–4.2s at (110, 878). Film burn 5.2–6.15s on a 480x270 canvas scaled 4x: with s = (t − 5.2) / 0.95 the radius is 12 + 740 × s^1.55, origin (496, 104) at the right edge. Draw the union of 30 body circles (radius 0.2–0.5 of R, extent 0.88–1.06 of R) and 44 small rim circles (radius 0.025–0.075 of R), with a wobble of 5% per frame, once per colour layer from the outside in: #2b1307 (+12px radius), #9e2a08 (+8), #ff6a12 (+5), #ffb52e (+2.5), core #fff2c6 (−3), with a 16px orange shadow glow on the first layer, plus 9 translucent amber bubbles inside the core. Brighten the photo by up to 22% as it grows. Fade a #fff3d9 whiteout in 6.08–6.22s, with a screen #ff8a2a layer to 0.8 by 6.3s; cut to the leader at 6.3s. Leader 6.3–11s: warm black with a faint radial glow, 40x28px sprocket holes every 70px at y 26 and y 1026, white fading out 6.3–6.9s (amber 6.3–7.3s). Stop weave, dust and scratches at the cut; keep grain in screen blend at 0.09 and a mild flicker on the background only. Lockup: a 170px film-frame mark (amber gradient rounded square, dark frame with a sunset, sprocket holes) scales 0.92→1 over 6.95–7.75s, the letters of Marlow (140px serif) rise 14px and fade in from 7.2s with a 0.07s stagger, the tagline Every photo, a film still. (44px, #c9a874) fades in 7.75–8.35s, and the lockup holds completely still to 11.0s.

## Often confused with

- [Light Leak Transition](./light-leak-transition.md): Light Leak Transition washes a coloured glow across the cut between app screens; Film Grain Effect puts a full film texture (grain, weave, flicker, dust, scratch) over one photo and ends with a burn-out into a dark leader.
- [Foreground Wipe and Flash Transition](./wipe-flash-transition.md): Foreground Wipe & Flash blows out to white with a clean glow or a passing object; here the white comes from a bubbling, layered burn that grows from the edge like film melting in a projector.

## Source files

Runnable HyperFrames project, 4 files.

- https://motionboard.app/source/old-film/assets/road.jpg (217.2 KB)
- https://motionboard.app/source/old-film/hyperframes.json (318 B)
- https://motionboard.app/source/old-film/index.html (18.5 KB)
- https://motionboard.app/source/old-film/package.json (297 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "old-film/assets/road.jpg" "https://motionboard.app/source/old-film/assets/road.jpg"
curl -fsSL --create-dirs -o "old-film/hyperframes.json" "https://motionboard.app/source/old-film/hyperframes.json"
curl -fsSL --create-dirs -o "old-film/index.html" "https://motionboard.app/source/old-film/index.html"
curl -fsSL --create-dirs -o "old-film/package.json" "https://motionboard.app/source/old-film/package.json"
```

Read `old-film/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
