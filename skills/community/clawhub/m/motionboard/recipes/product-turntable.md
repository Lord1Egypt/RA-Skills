# Product Turntable

A flat black earbud case sits on a white background. Light comes up across it, it turns in space from front to side to back and to a three-quarter view, the lid opens to show two earbuds and a green status light, and the case slides left beside the Drift lockup.

- Position in a launch film: Product reveal
- Slug: product-turntable
- Preview video: https://media.motionboard.app/turntable.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/product-turntable/
- Film length: 10.8s, 1920x1080
- Original reference: Apple AirPods Pro 3 (YouTube, 0:06) https://www.youtube.com/watch?v=EMmKs8vMKhU&t=6s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `turntable`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A black silhouette lights up on white and turns all the way round
- The product spins in space, then the lid opens to show what is inside
- A 360 view of a product on a white background, ending on its logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 10.8s. Black silhouette 0–0.4s; light sweeps up left to right 0.4–2.7s (2.3s); turn 1.9–6.0s (4.1s, yaw 8°→394°: front, side, back, side, front three-quarter); camera pitch 10°→15° over the turn, then to 21° at 5.9–7.0s; lid opens 0°→46° at 6.0–7.1s; status light turns green at 6.05–6.55s; case slides left at 6.9–7.9s (1.0s) and stays still; lockup mark 7.5s (0.8s), wordmark 7.6s (0.9s), tagline 7.8s (0.8s), all settled by 8.6s and held to the end |
| Easing | Light sweep and pitch change power2.inOut; the turn sine.inOut (peak about 148°/s, average 94°/s); lid opening power3.out; slide power3.inOut; status light smoothstep; lockup rises expo.out |
| Camera | Locked frame with no zoom, perspective distance 2800px, looking down at the case: pitch 10° at the start, 15° at the end of the turn, 21° with the lid open. The case is centred at (960, 520) until it slides to x=700 and scales 1→0.9 |
| Subject | Pebble case 700x530x300px (superellipsoid, exponent 0.5 in profile and 0.8 in plan) cut by a seam 79.5px above centre into a base and a lid, groove 5px deep over 8px on each side; hinge barrel radius 22px and half-length 95px on the back wall; status light radius 8px, 46px below the seam; pairing button radius 21px on the back, 74px below the seam; two earbuds with 116x104x120px heads and 40px-wide stems lying toward the hinge, each with a 14px-radius mid-grey grille. About 17,000 cells, 112 around |
| Sync | Gloss and highlights appear only once a region is past half lit, so the material arrives after the shape; the turn starts at 1.9s, 0.8s before the light finishes; the status light turns green inside the lid opening (6.05–6.55s within 6.0–7.1s); the slide starts at 6.9s, 0.2s before the lid is fully open, and the lockup starts at 7.5s when the case is past the middle of its slide, so the two never overlap |
| Style | White seamless `#f5f6f8` (radial gradient `#fcfcfd` to `#eef0f3`), ink `#0f1115`, grey `#6b7079`, one accent green `#1fc98a` used only on the status light and the dot in the mark; the silhouette is flat black `rgb(14,14,17)`; Inter 700 wordmark at 208px with -0.055em tracking and a 48px tagline; soft floor shadow and a faint vignette, no grain |

## Why it works

The silhouette makes the viewer read the shape before the material: a flat black pebble on white has no detail, so the light that comes up across it is the first event of the film. Gloss and highlights only start once a region is more than half lit, so the form appears first as soft grey and the plastic appears after it. The turn is a real 3D rotation: the case is a mesh that is rotated and projected every frame, so the silhouette changes (a 700px-wide case becomes a 300px-deep edge at the side), the highlights slide across the surface and the groove at the seam moves with the angle. The back view shows the hinge and the pairing button, which tells the viewer the object is solid all the way round. The camera sits 10° above the case and rises to 21°, so the open lid and the two earbuds inside are visible from above. The lid opens only after the turn has ended, and the status light turns green during that opening, so the single accent colour marks the moment the product comes alive. Then the case slides left and holds still, and the lockup arrives beside it, which keeps the product on screen to the end.

## Prompt

> Build a 10.8-second, 1920x1080, 30 fps product turntable film called Product Turntable for a fictional product, Drift (wireless earbuds in a charging case). The frame is a white seamless: a radial gradient #fcfcfd to #f5f6f8 to #eef0f3 with a faint vignette, ink #0f1115, grey #6b7079 and one accent green #1fc98a. WebGL is not available on the render box, so draw the 3D product with a software renderer on one 1920x1080 canvas 2D, redrawn in one render(t) function from the timeline time (one linear proxy tween, no CSS animations, no random). Model the case as a superellipsoid pebble 700px wide, 530px tall and 300px deep (half sizes 350, 265, 150; exponent 0.5 in profile, 0.8 in plan), split by a seam 79.5px above the centre into a base and a lid. Inset both lips by up to 5px over 8px to cut a groove, add a hinge barrel along x (radius 22px, half-length 95px) on the back wall at seam height, a status light (radius 8px) 46px below the seam on the front and a pairing button (radius 21px) on the back. Tessellate 112 segments around and about 60 rows per half, with extra rows near the seam, and compute vertex normals from the grid. Each frame: rotate the vertices (yaw, then pitch; the lid also rotates about the hinge axis), project with a perspective distance of 2800px, cull back faces, sort cells back to front and fill each cell with a linear gradient between its left and right edge colours, stroked at 1.6px with the same gradient so no seams show. Shade every vertex: a key light from upper left, a weaker fill from the right, a cool shadow tone rgb(168,176,194) up to rgb(244,245,248), a Fresnel term, a reflected environment made of a top strip, a key softbox, a right kicker and two dark side cards for crisp edge reflections, darker edges and a darker groove. Timeline: 0–0.4s a flat black silhouette rgb(14,14,17) with no shadow; 0.4–2.7s the light sweeps from left to right with power2.inOut, each region going from black to grey diffuse first and to gloss and highlights once it is more than half lit, while a soft floor shadow fades in; 1.9–6.0s the case turns from 8° to 394° of yaw with sine.inOut (front, side, back, side, front three-quarter) while the camera pitch rises from 10° to 15°; 5.9–7.0s the pitch goes to 21°; 6.0–7.1s the lid opens 46° about the hinge with power3.out, showing two earbuds (116x104x120px heads, 40px stems pointing to the hinge, a 14px mid-grey grille on each head), and the status light fades from grey to green over 6.05–6.55s; 6.9–7.9s the case slides to x=700 and scales to 0.9 with power3.inOut, then stays still; the lockup sits to the right of it: a 104px mark at 7.5s, the wordmark Drift at 208px in Inter 700 at 7.6s and the tagline Quiet you can carry. at 48px at 7.8s, each rising 18–26px with expo.out over 0.8–0.9s, settled by 8.6s and held to 10.8s. For your own product, replace the case proportions, the seam height, the small features and the lockup; keep the order of beats: silhouette, light, turn, open, slide, lockup.

## Often confused with

- [Light Reveal](./light-reveal.md): Light Reveal uses a sweeping light to bring out the material of a product on black; here the light first lifts a flat black silhouette on white, and the product then turns through a full 3D rotation and opens.
- [Exploded View Animation](./exploded-view-animation.md): Exploded View separates the layers of a device and flies the camera into them; the Product Turntable keeps the product whole, turns it through 394° and opens only its lid.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/turntable/hyperframes.json (318 B)
- https://motionboard.app/source/turntable/index.html (27.7 KB)
- https://motionboard.app/source/turntable/package.json (298 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "turntable/hyperframes.json" "https://motionboard.app/source/turntable/hyperframes.json"
curl -fsSL --create-dirs -o "turntable/index.html" "https://motionboard.app/source/turntable/index.html"
curl -fsSL --create-dirs -o "turntable/package.json" "https://motionboard.app/source/turntable/package.json"
```

Read `turntable/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
