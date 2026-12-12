# Speed Lines Animation

Motionboard shot name: Speed Slam

On white paper, black speed lines stream right to left while a red Dash phone streaks in from the right and stops in the centre. The phone pulls back and slams forward into a burst of radial focus lines, with two inverted frames and a shake at the hit. A 12 MIN! caption lands beside it, the lines retract, a halftone dot field fades in and the Dash lockup settles.

- Position in a launch film: Product reveal
- Slug: speed-lines-animation
- Preview video: https://media.motionboard.app/speed-slam.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/speed-lines-animation/
- Film length: 11s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `speed-slam`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Black speed lines rush past while a phone flies in from the side
- The phone slams at the camera and the background turns into radial focus lines
- A comic-style 12 MIN! caption lands next to the phone

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11.0s. Horizontal lines run 0–2.4s; phone slides in 0.3–1.3s and holds; pull-back 1.0→0.8 at 2.1–2.4s; radial lines start and the slam 0.8→1.12 runs 2.4–2.667s; two inverted frames at 2.667–2.733s (frames 80 and 81); settle to 1.0 at 2.733–3.3s with the shake ending at 3.4s; phone slides 260px left at 4.55–5.1s; 12 MIN! slams in 5.0–5.2s and holds to 6.7s; lines retract 6.6–7.3s; phone leaves 6.65–7.15s; caption leaves 6.7–6.95s; halftone fades in 7.0–8.2s; mark 7.35–7.85s, wordmark 7.55–8.15s, tagline 8.0–8.5s; the lockup holds still from 8.5s to 11.0s |
| Easing | Phone entry uses a quartic ease-out; pull-back uses quadratic in-out; slam uses cubic ease-in; settle uses cubic ease-out; the side shift uses cubic in-out and the exit cubic ease-in; the caption comes in on a quadratic ease-in and then a damped-cosine overshoot; halftone fade is quadratic in-out; lockup mark power4.out, wordmark and tagline power3.out; the line streams move at constant speed and are redrawn in 2-frame steps with no easing |
| Camera | Locked frame. The only camera move is a shake of the whole layer: 26px from 2.667s decaying with exp(−6.5t) until 3.4s, and 14px from 5.2s decaying with exp(−11t) until 5.7s, random per frame with 80% as much vertical as horizontal. The slam is carried by the phone scale (0.8 → 1.12 → 1.0) and the frame itself stays at 1.0x. The canvas has an 80px bleed on every side so a shake never shows an edge |
| Subject | Dash phone 420x860px with a black body, 66px corners, a 14px bezel, a 9px white outline and a red screen: On the way at 56px, Arrives in 12 min at 30px, a scooter card, a route bar with a moving marker and a black courier card (Marco, Order #4827 at 28px); 64 horizontal streaks 2–11px thick and 160–1060px long running at 2800–8200px/s, 5 of them red, plus up to 10 trail streaks of up to 900px behind the phone while it slides in; 132 radial wedges with tips at 440px × the phone scale from its centre, 7 of them red; caption 12 MIN! at 150px, weight 800 italic, red fill with a 16px black stroke, an 11px black offset shadow and a 40px white halo, centred near (1330, 520); halftone grid of 30px spacing, black at 17% opacity, dot radius 1.6px at the centre growing to about 9.8px at the corners; lockup with a 160px red mark, Dash at 140px and Hot food, fast. at 44px |
| Sync | The horizontal lines stop and the radial lines start on the same frame (2.4s); the wedges converge from twice their radius while the phone scales up, so they arrive with it; the inverted frames and the shake start on the frame where the phone is at its largest, 1.12; the caption's impact and its 14px shake land together at 5.2s, 0.1s after the phone reaches its left position; the lines retract while the phone and caption leave at 6.6–7.3s, and the lockup starts at 7.35s only after the frame is clear; the halftone is complete at 8.2s, before the lockup settles at 8.5s |
| Style | White `#ffffff` paper, black ink `#111111`, one accent red `#ff3b30` (phone screen, caption fill, mark, 5 horizontal streaks and 7 radial wedges); inverted frames on `#0a0a0a`; Inter throughout, weight 800 italic for the caption and the wordmark; every line is a tapered triangle drawn on a canvas; no grain and no vignette |

## Why it works

Horizontal speed lines tell the eye that something moves fast, and radial focus lines pull the eye to one point. Switching from the first to the second on the frame the phone slams toward the camera turns arriving into hitting. Two inverted frames (black ground, white lines) sit on the phone's largest scale, as an impact panel does in manga, and a shake decays over the next 0.7s while the phone settles. The lines are redrawn every 2 frames (15 times a second) with small changes in length and thickness, which gives the flicker of hand-inked pages, and they come from a seeded generator keyed on the frame index, so any seeked frame looks the same. Every line is drawn behind the phone, so the phone stays the sharpest thing in the frame, and the focus lines keep a clean white circle around it. The caption 12 MIN! lands 0.1s after the phone reaches its left position, with a white halo and a hard black shadow so it reads over a field of black lines. The lines then retract, a quiet halftone fades in and the lockup follows. There is one accent colour, red #ff3b30.

## Prompt

> Build an 11-second, 1920x1080, 30 fps manga-style film called Speed Lines Animation for a fictional product, Dash (a food delivery app). White background, black ink #111111, one accent color red #ff3b30, font Inter. Draw all lines on one canvas of 2080x1240px (80px bleed on each side). Put all state in one render(t) function called from the onUpdate of a linear proxy tween on a paused GSAP timeline, with no CSS animations and no Math.random: take the frame index f = floor(t × 30) and seed a mulberry32 PRNG from f>>1 and the line index, so the lines are redrawn every 2 frames and every seeked frame is identical. The Dash phone is a 420x860px DOM element positioned from render(t): black body, 66px corners, 14px bezel, 9px white outline, red screen with On the way at 56px, Arrives in 12 min at 30px, a scooter illustration card, a route bar with a marker that moves along it and a black courier card (Marco, Order #4827 at 28px). Beat 1, 0–2.4s: 64 tapered horizontal streaks (triangles), 2–11px thick and 160–1060px long, run right to left at 2800–8200px/s, 5 of them red. The phone slides in from 1500px to the right over 0.3–1.3s with a quartic ease-out and a horizontal-only SVG Gaussian blur of 0.014 × its speed in px/s (cap 80px), with up to 10 black trail streaks behind it, and holds at the centre. Beat 2, 2.4–4.6s: the phone scales from 1.0 to 0.8 over 2.1–2.4s; at 2.4s the background switches to 132 radial wedges (7 red) that converge on the phone, with tips at 440px × the phone scale from its centre, widening out past the frame edge and leaving a clean white circle, redrawn every 2 frames. The phone slams from 0.8 to 1.12 over 2.4–2.667s with a cubic ease-in while the wedges rush in from twice their radius. On frames 80 and 81 invert the canvas: background #0a0a0a, white wedges 1.6x wider. Then settle the phone to 1.0 over 2.733–3.3s with a cubic ease-out and a damped 3° rotation, and shake the whole layer by 26px × exp(−6.5 × time since the hit) until 3.4s, with random offsets per frame. From 3.4s let the phone scale ±1.2% and the wedge radius ±4% as a slow breath. Beat 3, 4.6–6.6s: the phone slides 260px left over 4.55–5.1s and the wedge centre follows it; at 5.0–5.2s a caption 12 MIN! (150px, weight 800 italic, red fill, 16px black stroke, 11px black offset shadow, 40px white halo) scales from 2.8x to 0.92x on a quadratic ease-in, rotates to −7°, overshoots with a damped cosine and shakes the layer 14px. Over 6.6–7.3s multiply the wedge radius by 1 + 2.6u² until the lines leave the frame, slide the phone 1100px left over 6.65–7.15s and shrink the caption away over 6.7–6.95s. Over 7.0–8.2s fade in a halftone grid on the white (30px spacing on a 45° lattice, black at 17%, dot radius 1.6px at the centre up to about 9.8px at the corners). Lockup: a 160px red rounded-square mark with a black offset shadow and a white italic D with three speed streaks scales from 1.8x to 1 at 7.35–7.85s (power4.out); Dash at 140px, weight 800 italic, wipes in left to right at 7.55–8.15s (power3.out); the tagline Hot food, fast. at 44px rises at 8.0–8.5s. Everything holds completely still from 8.5s to 11s.

## Often confused with

- [Crash Zoom](./crash-zoom.md): Crash Zoom moves the camera, punching into a number and back out with a shake; in Speed Lines Animation the frame stays put and the phone slams toward it, with hand-inked streaks that turn from horizontal to radial.
- [Whip Pan Transition](./whip-pan-transition.md): Whip Pan Transition swaps one product for another with a horizontal motion smear; here one phone arrives behind a field of ink streaks, hits, and the film ends on radial focus lines and a caption.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/speed-slam/hyperframes.json (318 B)
- https://motionboard.app/source/speed-slam/index.html (18.1 KB)
- https://motionboard.app/source/speed-slam/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "speed-slam/hyperframes.json" "https://motionboard.app/source/speed-slam/hyperframes.json"
curl -fsSL --create-dirs -o "speed-slam/index.html" "https://motionboard.app/source/speed-slam/index.html"
curl -fsSL --create-dirs -o "speed-slam/package.json" "https://motionboard.app/source/speed-slam/package.json"
```

Read `speed-slam/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
