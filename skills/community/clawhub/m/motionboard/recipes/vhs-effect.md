# VHS Effect

Motionboard shot name: Tape Playback

A blue VCR screen with PLAY in the corner rolls into a phone showing a video diary app, with a large Rewind title beside it, all under tape noise and tracking bands. The display flips to REW, the picture rolls and the date stamp counts back to January 1, then the Rewind lockup settles and holds still.

- Position in a launch film: Opening
- Slug: vhs-effect
- Preview video: https://media.motionboard.app/vhs-tape.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/vhs-effect/
- Film length: 10.5s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `vhs-tape`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The blue PLAY screen rolls into the picture with tracking bands crossing it
- The display flips to REW, the picture rolls and the date stamp counts back
- After the rewind the tape noise fades and the logo holds still

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.5s. Blue PLAY screen 0–0.7s; cut to the picture with a vertical roll 0.7–1.25s; phone rises 0.75–1.55s; tiles start at 1.0s (0.09s apart, 0.5s each); title 1.3–2.0s, tagline 1.75–2.35s, stripes 2.1–2.7s; PLAY fades 2.0–2.3s; tracking bands 0–1.2s, 1.9–3.4s and 4.0–5.5s; rewind 5.8–6.4s; lockup mark 6.5s, wordmark 6.65s (0.6s), tagline 6.95s (0.5s), stripes 7.2s (0.45s); tape artefacts decay 6.4–7.8s; still hold from 7.8s to the end (2.7s) |
| Easing | Entrances and the roll settle power3.out (0.5–0.8s); tile and mark pops back.out (overshoot 1.7); rewind scene time and date count power3.inOut; tracking bands rise at constant speed; line wobble sine |
| Camera | Locked frame with a slow push-in from 1.00x to 1.03x over 0.7–5.8s and a 5px sine float on the phone; the vertical roll is the camera move: 0.9 frame heights settling to 0 over 0.7–1.25s, 3.3 frame heights of roll over 5.8–6.4s, a 0.35-frame settle over 6.4–6.9s |
| Subject | Phone 500x1020px at x 290, y 28, corner radius 66px, screen 472x992px; Today header 56px; six clip tiles 201x188px with a 14px gap and 28px duration labels; record button 416x76px. Title Rewind 130px weight 800 sheared -0.2 with a #ff4d2e offset shadow of 6.5px, tagline 48px #ffb88a, three 520x16px stripes #ff4d2e, #ff9a2e and #ffd23f. Lockup: mark 240px with a 63px corner radius and two cream left-pointing triangles, wordmark 190px, tagline 56px at 90% white, stripes 480x14px, the group centred vertically on the frame |
| Sync | The REW display, the roll and the backwards scene start on the same frame at 5.8s; the stamp reaches JAN 01 1998 12:00:00 AM as the roll ends at 6.4s; the lockup mark appears 0.1s after the lockup scene starts; tape artefacts reach zero at 7.8s, before PLAY finishes fading at 7.9s, so the hold is fully still |
| Style | VCR screen `#1f3fbf`, warm brown room `#2a1914` to `#1a0f0c` with amber bokeh, cream text `#fff1de`, coral accent `#ff4d2e`. Title in Inter 800; display in a 5x7 bitmap font (PLAY 63px tall, SP 56px, date stamp 42px, white with a 70% black shadow). Tape pass at 1280x720 scaled up: red and blue channels offset 3px and 2px and blurred 4px, noise of about ±12 levels from a 480x270 seeded array, 1–3 white dropout streaks on 55% of frames, scanlines 1px every 3px at 13% black, vignette 42% at the edge |

## Why it works

A VHS look is a clean picture with several separate tape artefacts layered on it, and viewers name each one: the blue PLAY screen says tape before anything else appears, chroma bleed softens the colour edges, a tracking band rolls up the frame, lines wobble sideways and the bottom rows tear. The picture is drawn once as a clean frame and then pushed through one per-row pass, so every artefact shares the same frame and the same noise. The on-screen display (PLAY, SP, the date stamp) stays crisp on top because a real VCR draws it after the picture, and that crispness makes the picture underneath read as degraded. The rewind at 5.8s gives the film a story: the display flips to REW, the picture rolls vertically and the scene plays backwards while the stamp counts back from December 6 to January 1. The lockup then lands and the tape artefacts decay to zero, so the final hold is a still frame with a light chroma bleed and static scanlines. The warm browns, cream text and the coral #ff4d2e stripes keep it a product film.

## Prompt

> Build a 10.5-second, 1920x1080, 30 fps product film called Tape Playback for a fictional product, Rewind (a video diary app). Draw the picture on a 1280x720 canvas, run it through a per-row VHS pass every frame, scale the result to 1920x1080 with CSS and put a crisp on-screen display (OSD) canvas on top. Everything is a pure function of timeline time: one paused GSAP timeline with a dummy tween whose onUpdate calls draw(tl.time()), and a seeded PRNG keyed on Math.floor(t*30) for all noise. No Math.random and no Date. Scene 0 (0–0.7s): flat blue #1f3fbf. Scene 1 (0.7–5.8s): a warm room (gradient #2a1914 to #1a0f0c with soft amber bokeh) and a phone 500x1020px at x 290, y 28 (corner radius 66px, dark screen 472x992px) showing the app: status row, a Today header at 56px, 6 clips · Dec 6, six warm gradient clip tiles 201x188px in two columns with 14px gaps and duration labels at 28px (0:28, 0:19, 0:31, 0:12, 0:44, 0:23) and a coral Record today's second button. On the right: a Video diary chip, the title Rewind at 130px weight 800 sheared -0.2 with a #ff4d2e offset shadow, the tagline Your year, on tape. at 48px in #ffb88a and three 16px stripes (#ff4d2e, #ff9a2e, #ffd23f). The phone rises 0.75–1.55s, tiles stagger from 1.0s every 0.09s, the title enters 1.3–2.0s, all power3.out; a slow push-in from 1.00 to 1.03. Scene 2 (from 6.4s): a 240px coral mark with two cream left-pointing triangles, the wordmark Rewind at 190px, the tagline at 56px in 90% white and three stripes, centred as a group, settled by 7.7s. VHS pass per row: (1) chroma bleed: offset red 3px and blue 2px in opposite directions and box-blur red and blue 4px, green 1px; (2) four Gaussian bands of horizontal wobble (1.6–2.6px, sine in time and y); (3) tracking bands 54px tall that mix 55% toward a noisy bright value with sideways shifts up to 9px, rising at constant speed during 0–1.2s, 1.9–3.4s and 4.0–5.5s; (4) head-switching tear on the last 16 rows, shifted up to 34px; (5) noise of about ±12 levels from a 480x270 seeded array sampled up to 1280x720; (6) 1–3 white dropout streaks 40–260px long on about half the frames; (7) grade: saturation 0.88, contrast 0.94, warm lift. Over it add static scanlines (1px of 13% black every 3px) and a vignette. OSD in a 5x7 bitmap font with a 70% black shadow: PLAY ▶ top left (63px tall, 0–2.0s, gone by 2.3s), SP top right (56px), and a bottom-left stamp (42px) DEC 06 1998  12:04:31 AM counting seconds from 0.7s. At 0.7s the picture arrives with a vertical roll (offset of 0.9 frame heights easing to 0 in 0.55s, a dark sync bar at the wrap). Rewind 5.8–6.4s: the OSD reads ◀◀ REW, the picture rolls 3.3 frame heights, 9 random noise bars (6–76px tall, shifted 25–80px) are redrawn each frame, scene time runs backwards from 5.8s to 0.8s with power3.inOut and the stamp counts back to JAN 01 1998 12:00:00 AM. From 6.4s the lockup scene shows with a small roll settle; PLAY ▶ returns until 7.5s and fades by 7.9s. Decay all tape intensity to zero from 6.4s to 7.8s (power3.out, chroma bleed down to 2px) so that from 7.8s to the end every frame is identical: gentle chroma bleed, static scanlines, vignette, SP and the stamp. Replace the Rewind screens, copy and colours with the user's own product.

## Often confused with

- [Thermal Camera Effect](./thermal-camera-effect.md): Thermal Camera Effect recolours a device in false colour with a heat layer that wipes away; VHS Effect keeps the warm picture colours and degrades it with tape artefacts, then rewinds to a clean lockup.
- [Dither Effect](./dither-effect.md): Dither Effect turns images into coarse dots in four colours as a deliberate style change; VHS Effect keeps the image colours and softens them with chroma bleed, wobbling lines and rolling tracking bands.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/vhs-tape/hyperframes.json (318 B)
- https://motionboard.app/source/vhs-tape/index.html (30.8 KB)
- https://motionboard.app/source/vhs-tape/package.json (297 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "vhs-tape/hyperframes.json" "https://motionboard.app/source/vhs-tape/hyperframes.json"
curl -fsSL --create-dirs -o "vhs-tape/index.html" "https://motionboard.app/source/vhs-tape/index.html"
curl -fsSL --create-dirs -o "vhs-tape/package.json" "https://motionboard.app/source/vhs-tape/package.json"
```

Read `vhs-tape/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
