# Ken Burns Effect

Motionboard shot name: Photo Pan

A coastal village street at golden hour pushes in slowly toward the sea while a label names it Calla Steps. A lake with an alpine cabin pulls out and pans across the water, and a lantern market street pans upward. The last photo shrinks into the trip card of a phone beside the Wayfare lockup.

- Position in a launch film: Product reveal
- Slug: ken-burns-effect
- Preview video: https://media.motionboard.app/photo-pan.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/ken-burns-effect/
- Film length: 11s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `photo-pan`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A slow zoom and drift across a still photo
- Each photo keeps moving while it dissolves into the next one
- The last photo shrinks into a phone screen as the trip card

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Photo 1 moves 0–3.0s; photo 2 dissolves in 2.4–3.0s and moves 2.4–5.4s; photo 3 dissolves in 4.8–5.4s and moves 4.8–7.5s; captions enter at 0.45s, 2.75s and 5.2s (0.5s each) and leave at 2.3–2.55s, 4.8–5.05s and 6.95–7.2s; brand bug and progress segments clear 6.8–7.1s, vignette 6.9–7.3s; phone rises 7.0–7.9s; photo 3 docks into the phone 7.1–8.05s; Lantern Row chip lands 8.15–8.6s; lockup 7.9–8.7s, then everything holds still to 11s |
| Easing | The three Ken Burns drifts are linear (ease none) on scale, x and y; the cross-dissolves use sine.inOut; captions enter with power3.out and leave with power2.in; the phone rise uses expo.out; the dock uses power3.inOut; the chip uses power3.out; the mark uses back.out(1.5), the wordmark expo.out and the tagline power2.out |
| Camera | Each photo is a 1920x1080 image with a base scale of 1.08 for pan room, and \|x\| ≤ 960 × (scale − 1) and \|y\| ≤ 540 × (scale − 1) at every moment so no edge shows. Photo 1: zoom 1.00→1.16 (scale 1.08→1.253), x 0→−229px, y −22→81px, drifting toward the sea at the top right. Photo 2: zoom 1.18→1.02 (scale 1.274→1.102), x 250→−95px, y 40→30px, a pull-out panning left to right across the lake. Photo 3: zoom 1.10→1.20 (scale 1.188→1.296, about 1.18 at 7.0s), x 20→−118px, y −95→142px, panning upward along the street toward the lanterns |
| Subject | Three 2400x1350px photos (coastal village at golden hour, cabin by an alpine lake, lantern night market); caption labels at the bottom left, 80px from the left and 76px from the bottom, white at 96% with 32px corners, a 64px coral pin circle, place name 40px bold and a line such as Day 1 · 3 nights at 28px in #5a6b6f; brand bug at the top left (48px mark, Wayfare at 34px bold white) and three 84x8px progress segments at the top right; a 460x940px phone at x=350, y=70 (bezel radius 70px, screen 432x912px, radius 56px) with the header Your trip · 9 days at 32px, a 396x344px hero slot with 28px corners, three 28px rows, Est. total $2,140 and a teal Open itinerary button; lockup right of the phone from x=930: a 108px mark, Wayfare at 124px, Every trip, beautifully planned. at 40px |
| Sync | Each label finishes leaving 0.2s or 0.15s before the next enters; the progress segments fill 0.3–2.9s, 2.9–5.3s and 5.2–6.9s with the photos; the phone starts rising at 7.0s, 0.1s before photo 3 starts to shrink; the dock ends at 8.05s and the chip lands 0.1s later; the mark starts at 7.9s as the phone finishes rising, and the tagline settles at 8.7s, so the lockup holds still for 2.3s |
| Style | Warm paper ground `#f3ede1` with a faint static grain, ink `#0f2f35`, teal `#0f3d44`, one accent coral `#ff6a4d`; Inter throughout, wordmark weight 700; a vignette on the photos (radial, 42% dark at the edges) and a soft drop shadow `0 26px 44px` on the docking photo; the film fades up from 80% black over 0.7s |

## Why it works

Each photo gets one slow, constant move, and the eye follows the drift through the whole shot. The three moves differ in direction: a push-in toward the sea at the top right, a pull-out that pans left to right across a lake, and an upward pan along a street toward the lanterns. A viewer reads them as three different camera moves even in a contact sheet, because the first and last frame of each photo are clearly framed differently. The cross-dissolves are 0.6s and the moves keep running through them, so the picture never stops while it changes. The place name sits on a white label at the bottom left, and each label leaves completely before the next one enters, so two labels never show together. The last photo then shrinks into the hero slot of a trip card on a phone that rises from below, which turns the travel pictures into the product itself, and the Wayfare lockup sits beside the phone. The film uses the photos' own colours on a warm paper ground with one accent, coral #ff6a4d.

## Prompt

> Build an 11-second, 1920x1080, 30 fps product film called Photo Pan for a fictional product, Wayfare (a travel planning app). Paper background #f3ede1, ink #0f2f35, teal #0f3d44, one accent coral #ff6a4d, font Inter. Use three of the user's own landscape photos (16:9, at least 2400px wide) in place of any generated image, and name the places on the captions after them (here Calla Steps, Lake Varen, Lantern Row). Each photo is a 1920x1080 image inside a wrapper with overflow hidden. Move it with GSAP tweens on scale, x and y with ease none and the default centre origin, from a base scale of 1.08 so there is room to pan; keep |x| ≤ 960 × (scale − 1) and |y| ≤ 540 × (scale − 1) at every moment so no edge shows. Photo 1 runs 0–3.0s: zoom 1.00→1.16 (scale 1.08→1.253), x 0→−229, y −22→81, drifting toward the sea at the top right. Photo 2 runs 2.4–5.4s: zoom 1.18→1.02 (scale 1.274→1.102), x 250→−95, y 40→30, a pull-out that pans left to right across a lake. Photo 3 runs 4.8–7.5s: zoom 1.10→1.20 (scale 1.188→1.296), x 20→−118, y −95→142, panning upward along a street toward lanterns. Photo 2 fades in over photo 1 at 2.4–3.0s and photo 3 over photo 2 at 4.8–5.4s (opacity, sine.inOut); every photo keeps moving through its dissolve. Add a radial vignette (42% dark at the edges), fade the film up from 80% black over 0.7s, a Wayfare brand bug at the top left (48px mark, 34px bold white word) and three 84x8px progress segments at the top right that fill linearly over 0.3–2.9s, 2.9–5.3s and 5.2–6.9s. Each photo has a white caption label at the bottom left (80px from the left, 76px from the bottom, 96% white, 32px corners, shadow): a 64px coral pin circle, the place name at 40px bold and a line such as Day 1 · 3 nights at 28px in #5a6b6f. Captions enter at 0.45s, 2.75s and 5.2s (0.5s, power3.out, rising from 28px) and each leaves completely, with a 14px drop over 0.25s, at 2.3s, 4.8s and 6.95s, so two labels never show together. Clear the bug, segments and vignette at 6.8–7.3s. From 7.0s a 460x940px phone (bezel radius 70px, screen 432x912px with radius 56px) rises 300px from below at x=350, y=70 (expo.out, 0.9s) under the photo layer. Its screen is a trip card: the header Your trip · 9 days at 32px, a 396x344px hero slot with 28px corners, three 28px rows (Calla Steps Days 1–3, Lake Varen Days 4–6, Lantern Row Days 7–9), Est. total $2,140 and a teal Open itinerary button. Drive the dock from one function of timeline time called from the onUpdate of a linear proxy tween: at 7.1–8.05s (power3.inOut) scale photo 3 down to 0.3185 about its centre, move its centre to the slot centre (580, 380 plus the phone's remaining rise offset) and clip it with an inset that ends at 396x344px with 28px corners, so it becomes the hero image. A white Lantern Row chip (28px text) lands on it at 8.15–8.6s. The lockup sits right of the phone from x=930: a 108px mark (teal rounded square, dotted route, coral pin) scales in with back.out at 7.9–8.55s, the word Wayfare at 124px weight 700 slides in at 8.0–8.7s and Every trip, beautifully planned. at 40px rises at 8.15–8.7s. Everything holds still from 8.7s to 11s. Use one paused GSAP timeline, no CSS animations and no Math.random.

## Often confused with

- [Device Push-in Focus](./device-push-in-focus.md): Device Push-in Focus moves the camera across one device and its keys; Ken Burns Effect pans and zooms across still photos and ends with the last photo docking into a phone.
- [Photo Collage Animation](./photo-collage-animation.md): Photo Collage Animation shuffles a stack of cards and scatters them to the frame edges; Ken Burns Effect shows one photo at a time full frame and moves slowly across each.

## Source files

Runnable HyperFrames project, 6 files.

- https://motionboard.app/source/photo-pan/assets/kb1.jpg (691.6 KB)
- https://motionboard.app/source/photo-pan/assets/kb2.jpg (554.5 KB)
- https://motionboard.app/source/photo-pan/assets/kb3.jpg (731.8 KB)
- https://motionboard.app/source/photo-pan/hyperframes.json (318 B)
- https://motionboard.app/source/photo-pan/index.html (16.7 KB)
- https://motionboard.app/source/photo-pan/package.json (298 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "photo-pan/assets/kb1.jpg" "https://motionboard.app/source/photo-pan/assets/kb1.jpg"
curl -fsSL --create-dirs -o "photo-pan/assets/kb2.jpg" "https://motionboard.app/source/photo-pan/assets/kb2.jpg"
curl -fsSL --create-dirs -o "photo-pan/assets/kb3.jpg" "https://motionboard.app/source/photo-pan/assets/kb3.jpg"
curl -fsSL --create-dirs -o "photo-pan/hyperframes.json" "https://motionboard.app/source/photo-pan/hyperframes.json"
curl -fsSL --create-dirs -o "photo-pan/index.html" "https://motionboard.app/source/photo-pan/index.html"
curl -fsSL --create-dirs -o "photo-pan/package.json" "https://motionboard.app/source/photo-pan/package.json"
```

Read `photo-pan/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
