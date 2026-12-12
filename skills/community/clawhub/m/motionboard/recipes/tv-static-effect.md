# TV Static Effect

Motionboard shot name: Channel Change

A grey, frozen video call plays on an old CRT in a dim living room. The channel changes to full-screen snow, the camera pushes into the screen until the case is gone, and the picture rolls once into a colourful Relay call before the lockup.

- Position in a launch film: Transitions
- Slug: tv-static-effect
- Preview video: https://media.motionboard.app/static-cut.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/tv-static-effect/
- Film length: 11s, 1920x1080

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `static-cut`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The TV changes channel to snow, the camera pushes into the screen and a clean picture rolls in
- A grey, frozen old picture cuts to static and lands on a colourful new one
- Static fills the whole screen for a moment, then the picture locks in with a flash and a roll

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Fade in from black 0–0.6s; old picture 0–3.0s; the old picture flares 2.88–3.0s; channel change and snow at 3.0s (snow opacity 0→1 in 0.05s); OSD CH 03 off at 3.0s, CH 04 on at 3.04s, OSD fades 3.7–3.9s; push into the screen 3.0–3.9s (0.9s); full-frame snow about 3.75–4.5s (0.75s); flash 4.45–4.85s; vertical roll 4.5–5.1s (0.6s); control bar rises at 5.0s (0.55s); You're live pill at 5.1s (0.5s); speaker rings 5.15–6.95s; call screen fades out 7.0–7.45s (0.45s); lockup 7.55–8.65s; the lockup holds still from 8.65s to the end (2.35s) |
| Easing | Slow drift linear; push into the screen power2.inOut; vertical roll power4.out; flash fade power2.out; pill `back.out(1.8)`; control bar and lockup expo.out (`cubic-bezier(0.16,1,0.3,1)`); call screen fade power2.in; spinner `steps(36)`; the snow is redrawn every frame with no easing |
| Camera | The frame centre stays on the screen centre (960, 540). Slow push 1.00→1.06x, linear, over 0–3.0s; push 1.06→2.9x over 3.0–3.9s so the 780x624px screen grows past the frame and the case leaves it (the screen covers the frame from about 3.75s); the call screen drifts 1.00→1.03x over 4.5–7.45s; the lockup holds still |
| Subject | Wood-grain CRT case 1100x800px, radius 56px, in a dim living room (wall `#0c0a09`, a lit floor lamp, a framed picture, a wood cabinet), with a black bezel 824x668px, a screen 780x624px with a bulged outline (border-radius 110px / 90px), a control plate with 8 speaker slots, two knobs and a red LED, and a rabbit-ear antenna. Over the glass: 2px scanlines every 4px (faded to 30% during the push), a radial vignette and a curved highlight. Old picture: a grey video call, Relay header 30px, 2x2 grid of 350x244px tiles; two tiles hold a frozen silhouette that jumps at 0.5, 1.3, 1.45, 2.4 and 2.75s (tile 1) and 0.9, 1.0, 1.9 and 2.6s (tile 3), two tiles hold a spinner turning 1080° in 36 steps with Connecting… at 36px; OSD CH 03 in 56px bold monospace. Snow: 260x208px canvas shown at 780x624px with image-rendering: pixelated; per pixel a smoothstep of a seeded random value, brightness (24 + 236 × v) × a frame gain of 0.9–1.02, 20% of pixels repeat their left neighbour, 5% of rows 1.35x brighter, a ±7% row hum with every 17th row 14% darker, and a roll bar 17% of the height each side (dimming to 0.38) rising at 0.42 screen heights per second. Call screen: top bar with the mark and Relay (38px), a 600x90px pill reading You're live (44px) with a pulsing white dot, a timer counting from 00:41, four 700x350px tiles (radius 30px, gradient avatars, 30px name chips) at (250,146), (970,146), (250,516) and (970,516), and an 880x100px control bar at y 900 with a red Leave button (28px). The roll uses two stacked copies of the call screen with a 70px black bar between them. Lockup: 150px mark, Relay 140px, tagline 44px |
| Sync | The snow appears, CH 03 goes off and the wall glow rises (0.18→0.95) within the first 0.08s after 3.0s; the push starts on the same frame; the flash peaks at 4.5s and the roll starts on that frame, so the cut from snow to the call screen is hidden by the flash; the pill pops at 5.1s while the control bar is already rising; each speaker ring starts at 5.15, 5.75 and 6.35s on a different tile; the lockup starts 0.1s after the call screen is fully gone |
| Style | Dark living room (wall `#0c0a09`), grey old picture (`#6d746f` to `#4a504c`), OSD green `#62ff82`; call screen `#0a0b10` with one accent gradient `#5b7cff` to `#7a4dff`; lockup on `#09090b`; UI and wordmark in Inter (wordmark 700); OSD and timer in a monospace stack; a static vignette over the whole film |

## Why it works

Three things change on the same frame at 3.0s: the old picture is replaced by snow, the OSD flips from CH 03 to CH 04 and the wall lights up cold white, as it does when a real set tunes to an empty channel. The snow is the cut. The camera then pushes from 1.06x to 2.9x while the snow keeps changing, so the viewer moves into the screen until the case is gone and only snow is left for about 0.75s. The snow is a small 260x208 canvas scaled 3x with hard pixels and a new seeded pattern every frame, with a slow dark roll bar and a row hum, so it reads as a live signal and the film renders the same every time. The picture then locks in with a short flash and a single vertical roll with a black sync bar, which is how a CRT recovers its picture. The old world is grey and frozen, moving only in stepped jumps; the new one is colourful and smooth, so the change reads as a before and an after. The Relay lockup appears after the call screen has faded out and holds still for 2.35s. There is one accent, a blue-violet gradient from #5b7cff to #7a4dff.

## Prompt

> Build an 11-second, 1920x1080, 30 fps product film called Channel Change for a fictional product, Relay, a team video calls app. Scene A is an old CRT television in a dim living room. Scene B is the clean Relay call screen that a channel change lands on. Use dark #0a0b10 for scene B and one accent gradient, #5b7cff to #7a4dff.
>
> Build the TV in HTML and CSS: a 1100x800 px wood-grain case (radius 56 px) placed so the screen centre sits at the frame centre, a 780x624 px screen with a bulged outline (border-radius 110px / 90px) in a black bezel, a control plate with two knobs, and a rabbit-ear antenna. Over the glass add 2 px scanlines every 4 px, a radial vignette and a curved highlight.
>
> The old picture is a dull grey video call: a Relay header (30 px) and a 2x2 grid of 350x244 px tiles. Two tiles hold a frozen silhouette that jumps in stepped moves (at 0.5, 1.3, 1.45, 2.4 and 2.75 s). Two tiles hold a spinner turning 1080° in 36 steps over 3.0 s and Connecting… at 36 px. A green monospace OSD reading CH 03 (56 px bold, #62ff82, with a glow) sits at the top right of the screen.
>
> Fade in from black over 0.6 s and push the camera linearly from 1.00 to 1.06 over 0–3.0 s. At 3.0 s change channel: a 260x208 px canvas scaled 3x with image-rendering: pixelated covers the screen (opacity 1 in 0.05 s), the OSD flips to CH 04 (CH 03 off at 3.0 s, CH 04 on at 3.04 s, fading out 3.7–3.9 s) and a cold white wall glow rises from 0.18 to 0.95 opacity. From 3.0 to 3.9 s push the camera to 2.9x (power2.inOut) so the screen fills the frame and the case leaves it.
>
> Draw the static from timeline time, in a function called from an onUpdate on the paused GSAP timeline: frame = floor(t × 30) seeds a mulberry32 generator (frame × 7717 + 101), never Math.random. Each pixel is a smoothstep of a random value with brightness (24 + 236 × v) × a frame gain of 0.9–1.02; 20% of pixels repeat their left neighbour, 5% of rows are 1.35x brighter, and a dark roll bar (down to 0.38) moves up at 0.42 screen heights per second. Full-frame snow lasts from about 3.75 to 4.5 s.
>
> At 4.45 s a near-white flash reaches 0.9 opacity in 0.05 s, then fades over 0.35 s from 4.5 s. Under it scene B rolls in vertically: stack two copies of scene B with a 70 px black bar between them and move the column 1150 px down over 0.6 s (power4.out) from 4.5 s, easing brightness 1.8 and saturation 0.3 back to 1.
>
> Scene B shows a top bar with the Relay mark and name, a 600x90 px accent pill reading You're live (44 px), four 700x350 px tiles with radius 30 px (gradient avatars, 30 px name chips) and an 880x100 px control bar with a red Leave button. The pill pops in at 5.1 s (scale 0.7 to 1, 0.5 s, back.out(1.8)), the bar rises at 5.0 s (expo.out), an accent ring moves between speakers at 5.15, 5.75 and 6.35 s, and the scene drifts from 1.00 to 1.03 and fades out over 7.0–7.45 s.
>
> Lockup on #09090b: the 150 px Relay mark (accent rounded square, white dot, three arcs) scales from 0.5 to 1 at 7.55 s (0.8 s, expo.out), Relay (Inter 700, 140 px) slides in letter by letter from 7.75 s (0.7 s, expo.out, 0.05 s apart) and the tagline Every call, crystal clear. (44 px) rises at 8.15 s. Everything is settled at 8.65 s and holds still to 11 s.

## Often confused with

- [Smash Cut](./smash-cut.md): Smash Cut hard-cuts in one frame from a loud crowd scene to a black frame; TV Static Effect changes channel through snow that fills the screen while the camera pushes into it, then a flash and a vertical roll land the next picture.
- [Foreground Wipe and Flash Transition](./wipe-flash-transition.md): Wipe and Flash Transition covers the frame with a foreground object or a blow-out to white; here the cover is full-screen snow that starts inside a television, and the flash only marks the moment the picture locks in.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/static-cut/hyperframes.json (318 B)
- https://motionboard.app/source/static-cut/index.html (31.5 KB)
- https://motionboard.app/source/static-cut/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "static-cut/hyperframes.json" "https://motionboard.app/source/static-cut/hyperframes.json"
curl -fsSL --create-dirs -o "static-cut/index.html" "https://motionboard.app/source/static-cut/index.html"
curl -fsSL --create-dirs -o "static-cut/package.json" "https://motionboard.app/source/static-cut/package.json"
```

Read `static-cut/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
