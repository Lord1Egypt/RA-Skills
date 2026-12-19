# Visual rules

## For every style

1. **Readable text comes first.**
   - With floating text, put the subject right of centre (`fx` ≈ 0.70–0.76). Aim a little above the subject (about 0.4 of its radius) so it sits below the text block; this holds better than pushing `fx` further or narrowing cards.
   - Behind the text, avoid bright spots, dense lines and high-contrast edges.
   - Cover and end titles sit on the left, so keep the left third calm and fairly dark.
2. **One landmark per zone.**
   - Build the detail into the landmark: a lattice truss, collars, doors and windows, eaves, lamps.
   - Do not scatter small props. Before adding anything, ask which kind it is: detail on the main structure is welcome; a scattered decoration should probably go.
3. **No game feel.**
   - No bouncing, shaking, flashing, confetti or speed lines.
   - Camera moves ease in and out.
   - Ambient motion is slow: breathing, swaying, drifting.
4. **Transitions keep the subject.**
   - When the camera pulls back and pushes in, both ends stay in frame.
   - No black or flat-colour frames, and no passing through walls.
5. **Reproducible randomness.** Every random number comes from `api.rnd(seed)`, so each build draws the same picture and screenshots compare.

## Text in the scene (`"text": "world"`)

1. **The carrier must make sense.** Words go on a thing that would really show them (a display shows alerts, a notice shows instructions, a nameplate shows specs), or on callouts pinned to the things they describe. A menu board never carries drainage advice.
2. **Put the slide's title inside the anchored element**, together with its content, so the whole page sits on the object. A title left floating beside a surface collides with it.
3. **The page is a thing in the world.** A `data-on` page is shot in its surroundings: the carrier fills about half the frame and the scene shows around it. So a page of words needs a carrier that is big in the world, one you would read from a few steps back: a street billboard, a screen on a facade, a station or bus-stop display, a large notice board, an exhibition panel, a whiteboard, a book spread. A phone, a nameplate or a label carries a few words, not a page. (`carrier` check: the words cover at most half the frame.)
4. **Big enough to read.** Anchored text must be at least 14 px on a 720 px high screen once settled (`read` check); the engine comes closer when text would be under 16 px, which costs surroundings. Short text on a large carrier reads best; split long pages across callouts or two surfaces (a book's two pages).
5. **Keep the line of sight clear.** The camera stands a few metres in front of the carrier, slightly to one side. Nothing opaque goes in that space (a post, a lamp, a tree trunk): the engine draws it over the words, and the `carrier` check fails a page when more than 8% of its words are hidden. Rain, glass and people passing at the edges are fine; they make it real. Mount wall items on the front-most plane at that height.
6. **People stay at the edges.** They give scale and life, never stand in front of a carrier or the subject, and face their task rather than the camera.

## Styles

### Engineering glow (default for technical and business talks)

- A near-black background (around `#04060A`), and fog of the same colour.
- Thin, bright lines with additive halos beside them. Use `api.glow`; the stage adds a soft bloom on a dark background by itself (scene-contract.md), so write no post-process of your own.
- One key colour and one secondary (e.g. cyan `#4FD8FF` and teal `#3BE0A0`). Secondary lines are a muted grey-blue.
- Structures as wireframes and translucent faces rather than solid materials.

### Natural (meadow, coast, forest)

- Low golden-hour or early-morning light. The sky needs enough depth for white text to hold.
- Repeated things (grass, flowers, trees) are instanced, with a wind-sway vertex animation.
- Distance fades into the sky through fog, with no hard horizon.

### Weather (rain, snow, mist)

- Cool greys with a few warm practical lights (windows, lamps).
- Rain or snow wraps around the camera, so it never runs out.
- Lightning and other strong light is rare and soft. Never flash the whole screen white over the text.

### Interior

- A dim ambient light with a few warm lamps and one cool window light.
- One shadow-casting light with soft shadows.
- Materials use canvas-drawn textures (wood grain, concrete, fabric), not flat plastic colours.
- The camera walks the room and never passes through walls or furniture.

### Cartoon

- Stepped shading (3–4 bands) with dark outlines.
- A restrained palette. Picture-book, not mobile game.
- Bright scenes need extra care on the left of the cover and end. A dusk or deep sky, or open sea, can hold white titles there.

## Checking the screenshots

Go through `sheet.png` frame by frame:

| Check | What failing looks like |
| --- | --- |
| Clean text area | bright lines, spots or signs behind a title or a card |
| Subject in place | the subject out of frame, cut in half, or too small to read |
| Cover has presence | the subject fills a small corner and most of the frame is empty |
| End looks back | nearly the same shot as a content page |
| Continuous transitions | a filmstrip frame where the subject vanishes or the world suddenly changes |
| Right layering | zones sit higher, lower, nearer or further as agreed in step 3 |
| Working fallback | the `fallback` frame shows the flat deck with legible text |
