# Thermal Camera Effect

Motionboard shot name: Thermal Scan

A phone seen from the back at a slight angle glows in false colour: a white-hot spot at the chip spreads through the cooling chamber while a large readout falls from about 46°C to about 40°C. The heat layer wipes away top to bottom, the plain phone slides right, the caption Cooler under load. appears, and the Ember lockup follows.

- Position in a launch film: Product reveal
- Slug: thermal-camera-effect
- Preview video: https://media.motionboard.app/thermal-scan.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/thermal-camera-effect/
- Film length: 11s, 1920x1080
- Original reference: Apple iPhone 17 Pro (YouTube, 0:17) https://www.youtube.com/watch?v=TNhX1uR2vO8&t=17s
- Original reference: Apple iPhone 18 Pro (YouTube, 0:38) https://www.youtube.com/watch?v=Q3zwkxqh1t0&t=38s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `thermal-scan`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A false-colour heat map glows over the phone and the hot spot spreads out
- The temperature reading drops while the colours cool from white to yellow
- The thermal layer wipes away to the plain phone and the caption says Cooler under load.

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Phone rises 0.1–1.2s; thermal layer fades in 0.65–1.25s; readout and scale bar rise 0.7–1.5s; chip heats 0.7–2.4s (readout 28.3°C to about 46°C); status Hot spot at the chip 0.95–2.4s; chamber spreads the heat and the peak cools 2.4–5.0s (to about 40°C) with the status Chamber spreading the heat at 2.6–4.2s and Heat spread. Peak down. at 4.4–5.4s; readout and scale fade 5.4–5.8s; wipe to the plain render 5.6–6.4s while the phone slides right 5.6–6.3s; caption rises from 6.15s; phone and caption clear 8.0–8.3s; lockup 8.3–8.75s and holds to 11s |
| Easing | Phone rise, readout, caption and lockup use expo.out; the slow phone turn and the glass sheen use sine.inOut; the slide to the right uses power3.inOut; the wipe is power2.inOut; exits use power2.in; the status lines fade in with power2.out. The heat model is not tweened: every value is a smoothstep curve of timeline time |
| Camera | Locked camera. The phone turns slowly in CSS 3D with perspective 2400px: rotationY −20° to −10° and rotationX 6° to 3° over 0.1–6.0s, then to −22° and 5° over 6.0–7.8s, rotationZ fixed at −2.5°. It rises 50px from scale 0.95 to 1 on entry |
| Subject | Phone back 436x900px with a 76px corner radius, centred at x 960 before the slide, with 16 slabs 1.8px apart behind the face for the edge, three side buttons and a 190x190px camera plateau with three 70px lenses. Heat canvas 872x1800px drawn from a 146x300 field with bilinear upscaling, clipped to the outline. Field: chip hot spot 13.2°C with σ 34px plus a 2.5°C core with σ 16px; cooling drops the chip term by 88% and widens σ to 104px; vapour chamber is two rounded rectangles (226x528px r36 and 182x170px r32) with a front travelling 40→760px and a 9°C plateau; body glow 0.3→1.2°C, camera module 2.6°C and one wandering source 3.2°C with σ 30px. Palette of 8 stops over 28–46°C: navy rgb(5,8,52), blue, cyan, green, yellow, orange, red, white-hot rgb(255,248,230). Readout 128px weight 800 with a 72px unit; scale bar 26x580px with 30px labels; status lines 32px; caption 124px weight 700; lockup mark 156px, wordmark 200px, tagline 56px |
| Sync | The hot spot and the readout rise together over 0.7–2.4s and the readout peaks at about 46°C at 2.4s, the moment cooling starts and the plateau begins to fill. The scale marker, the readout colour and a warm glow behind the phone all follow the peak computed from the field on each frame, so number, colour and marker agree. The wipe and the slide to the right start together at 5.6s; the caption waits until 6.15s, when the phone has cleared x 950, before any text enters; the lockup starts at 8.3s, after the phone and caption are gone |
| Style | Background `#09090b` with a radial lift to `#151920` and a vignette reaching 55% black; one accent ember orange `#ff6a2b`; graphite phone back with a 14% white inner rim and a diagonal glass sheen; Inter throughout, weight 800 for the readout and 700 for caption and wordmark; no grain |

## Why it works

The heat map is computed from one temperature field that is redrawn every frame, so the spread follows physics. A hot spot at the chip rises first, then a front travels through the L-shaped vapour chamber and fills it with an even plateau while the chip's own peak falls. The viewer reads the cooling from three places that agree: the colour moves from white-hot to yellow-orange, the large readout drops from about 46°C to about 40°C, and the marker on the scale bar slides down. A thin 28–46°C scale and a THERMAL pill make the layer look like an instrument, and the false colour is clipped to the phone outline so the device stays the subject on a dark frame. The wipe back to the plain render runs top to bottom with a thin scan line, so the same phone appears again as a product. The caption Cooler under load. enters only after the phone has slid to the right and cleared the left half, so text and phone never overlap. The phone is a CSS 3D slab seen at a slight angle that turns slowly, which keeps it a solid object under the overlay. There is one accent color, ember orange #ff6a2b, used on the THERMAL dot and the lockup mark; the heat palette is the only other color.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark product film called Thermal Camera Effect for a fictional product, Ember (a phone with a vapour-chamber cooling system). Background #09090b with a radial lift to #151920 and a vignette, one accent color ember orange #ff6a2b, font Inter, and the heat palette as the only other color. Use one GSAP timeline plus one render(t) function driven by a linear proxy tween, with canvas 2D and no WebGL, no CSS animations, no random numbers and no grain. Draw the phone back in DOM and CSS 3D: a 436x900px face with a 76px corner radius and a graphite gradient, 16 stacked slabs 1.8px apart behind it for the edge, a 190x190px camera plateau with three 70px lenses, and a diagonal glass sheen. Put it in a wrapper with perspective 2400px and turn it slowly: rotationY −20° to −10° over 0.1–6.0s (sine.inOut), then to −22° over 6.0–7.8s. Add a 872x1800px canvas over the face, clipped to the outline. Each frame compute a 146x300 temperature field in °C from timeline time and map it through an 8-stop palette over 28–46°C: navy rgb(5,8,52), blue, cyan, green, yellow, orange, red, white-hot rgb(255,248,230); upscale it with bilinear smoothing and draw static component outlines, a chip square and dimple texture on top. Field: a chip hot spot of 13.2°C with σ 34px plus a 2.5°C core, rising over 0.7–2.4s; then 2.4–5.0s the chip term falls 88% and widens to σ 104px while a front travels from the chip through an L-shaped vapour chamber (two rounded rectangles) and builds a 9°C plateau; add a 0.3→1.2°C body glow, a 2.6°C camera warmth and one wandering 3.2°C source. Show a 128px weight 800 readout of the computed peak (28.3°C rising to about 46°C at 2.4s, then falling to about 40°C), coloured from the palette, with a 28px PEAK TEMPERATURE label, a 32px status line (Hot spot at the chip, Chamber spreading the heat, Heat spread. Peak down.), a THERMAL pill, and a 26x580px scale bar with 30px labels 46°C, 37°C, 28°C and a marker that follows the peak. Fade the thermal layer in at 0.65–1.25s and the readout and scale out at 5.4–5.8s. At 5.6–6.4s wipe the canvas away top to bottom (power2.inOut, 100px soft edge, thin orange scan line) to show the plain phone while it slides 250px right (power3.inOut, 5.6–6.3s). At 6.15s the caption Cooler / under load. rises in at 124px weight 700 on the left (expo.out); clear caption and phone at 8.0–8.3s. Lockup 8.3–8.75s: a drop-shaped 156px mark, Ember at 200px, the tagline Cool by design. at 56px, held still to 11s.

## Often confused with

- [X-Ray Effect](./x-ray-effect.md): X-Ray Effect dissolves between a chip and the phone shell from one camera position; Thermal Camera Effect keeps the phone outside view and lays a computed heat map over it, with a readout and scale that change as the heat spreads.
- [Exploded View Animation](./exploded-view-animation.md): Exploded View separates the phone into layers to show its parts; here the phone stays one solid body and the only layer that changes is the temperature colour map clipped to its outline.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/thermal-scan/hyperframes.json (318 B)
- https://motionboard.app/source/thermal-scan/index.html (24.0 KB)
- https://motionboard.app/source/thermal-scan/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "thermal-scan/hyperframes.json" "https://motionboard.app/source/thermal-scan/hyperframes.json"
curl -fsSL --create-dirs -o "thermal-scan/index.html" "https://motionboard.app/source/thermal-scan/index.html"
curl -fsSL --create-dirs -o "thermal-scan/package.json" "https://motionboard.app/source/thermal-scan/package.json"
```

Read `thermal-scan/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
