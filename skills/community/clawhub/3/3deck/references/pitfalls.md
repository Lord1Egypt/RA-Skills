# Pitfalls

Failures that real builds have hit, with what prevents each one. Read this before writing or changing a scene, and again before showing samples.

The order of defence:

1. The engine or the kit makes the mistake hard to make.
2. `lint.mjs`, which `build.mjs` runs, refuses the code pattern.
3. A `verify.mjs` check catches the result.
4. A rule here covers what no machine can judge.

When you fix something new, add it here in the same shape.

## The picture shakes

- **Seen as:** the cover "wobbles". Sea bands slid ±2 units, a boat rocked ±2.3°, a swing swung ±12°.
- **Why:** ambient motion was written by hand with large amplitudes, several of them at once.
- **Prevention:** use `api.motion` (`sway`, `bob`, `spin`, `pulse`, `along`). Its amplitudes and speeds are clamped. Shader-driven motion (water, foliage) must stay within the same limits:
  - edges move less than about 0.5 units
  - periods are longer than about 8 s
  
  Things that travel (`along`) carry only a small halo (`api.glow` size 3 or less): a large moving halo alone reads as a shaking patch of light. `pulse` amplitude is relative to the material's opacity; 0.1 is usually enough.
- **Check:** `calm` also moves the scene clock 9 s on in one step and fails when a large patch keeps changing (a shader that moves a large area too far; `lint.mjs` warns about shader clocks over 0.8 rad/s). `calm` audits the scene graph for objects that move by themselves (named in the message, with the `api.motion` call to use) and compares 7 idle frames over 2.4 s with camera drift off for shader motion and for anything that blinks faster than once every 3 s.

## A patch of the picture flickers

- **Seen as:** a region of about 9% of the frame (the wet-road reflection of a shop front in rain) whose brightness changed every second or so, on a page where nothing else moved. The calm check named it by position.
- **Why:** reflection streaks had their opacity set in `tick` by a product of two sines (periods of about 1.2 and 2.4 s). A hand-written brightness wobble is faster than it looks, and large additive areas make it obvious.
- **Prevention:** brightness changes go through `api.motion.pulse(material, { amp, period })` (amp <= 0.15, period >= 3 s), one material per streak so they do not pulse together, or they are left out. Lightning and other sudden flashes are not ambient motion; leave them out of a deck that is shown on a projector.
- **Check:** `calm` (pixel part): "something blinks faster than once every 3 s, in the lower ...".

## Faces that shimmer or flicker in blocks (z-fighting)

- **Seen as:** a lit doorway in the rain street that shimmered in dots and dark blocks on a real GPU while the camera rested; a beach whose shoreline crawled; the tower's console screens, seen from the cover and the end 150–200 units away.
- **Why:** two faces at the same place fight for the same depth, and which one wins changes with the tiniest camera move. The doorway was a flat quad placed exactly on the face of the door block. The beach met the sea at a grazing angle (a smoothstep that starts flat), so the two surfaces stayed within depth rounding of each other along a band.
- **Prevention:**
  - Keep a flat panel at least 1 cm off the face it sits on. The gap is absolute and depth rounding grows with the square of the distance: a face 1 mm proud reads fine up close but fights from far off, or when the kit is scaled up (the tower builds its modules at twice size). The kit screen's face stands 1 cm proud of its bezel for that reason.
  - Let ground cross water at a clear slope (0.15 or more), not tangentially.
  - A huge plane whose shader colours by world position (a sea with foam bands and glints): cut it into cells of a few hundred units (`new THREE.PlaneGeometry(30000, 30000, 120, 120)`). With two triangles the near plane clips them, the interpolated world position drifts as the camera moves, and band edges shimmer; `depth` reports it as a face (the plane) with nothing to fight.
  - Don't put two boxes with a shared face where both show.
- **Check:** `depth` renders each settled slide twice with different near planes and names the patch that changed, with the world position and colours of the two faces.

## Edges crawl and shimmer

- **Seen as:** wires, window grids, awning stripes and road markings whose edges sparkle while nothing in the scene moves.
- **Why:** an idle camera drift of a fraction of a degree moves every edge about a pixel a second, and each aliased step jumps. Scene textures without anisotropic filtering shimmer at a slant.
- **Prevention:** the default `gentle` camera stands still at rest (only `lively` drifts), and the engine gives every scene texture anisotropic filtering and mipmaps. Keep lines and stripes thicker than a pixel at the distance they are seen from.
- **Check:** look at the deck on the presenting machine (`verify.mjs --headed --dpr 2`); `depth` catches the flicker that comes from faces fighting.

## The camera makes people dizzy

- **Seen as:** a customer said the camera jumps too much; people prone to motion sickness feel it, and a busy camera pulls the eye away from the words.
- **Why:** moves were timed by distance only, so a half-turn around the subject or a long fly-through ran at a fixed 1 to 2.8 s however fast the view had to turn.
- **Prevention:**
  - The engine stretches each move until it stays within the deck's pace (`look.camera`, `gentle` by default: the view turns under 50°/s, the camera travels under 2.5 target-distances per second, the subject swings under 0.6 widths per second).
  - A move that would take longer than the pace allows dissolves instead (fade out, cut, fade in with a small push-in). `M` off and reduced motion always cut.
  - The slide's text waits until the camera has mostly arrived.
  - Keep pages of one chapter close together. Lay out zones along a route the camera follows with a steady heading rather than in a ring it has to turn around.
  - Keep a custom `travel()` smooth: no roll, no loops, eased at both ends.
- **Check:** `comfort` samples every page turn in both directions with the engine's real duration and fails when a move breaks the deck's pace, naming the slide pair. It reports how many moves dissolve; many dissolves mean the layout makes the camera turn too much.

## The page looks like a flat slide in a frame

- **Seen as:** a customer asked for the slide to *be* a billboard or a display in the scene. What they got was the bus-stop display filling the frame: a dark rectangle with text, the street gone. Nothing ever passed in front of the words, and the display was blank until its slide came on.
- **Why:**
  - The engine shot every carrier face-on at 76% of the frame.
  - The words were DOM drawn over the whole picture, so rain and people could not pass in front of them.
  - A carrier showed its page only while that slide was on.
- **Prevention (engine):**
  - A carrier is shot in its surroundings: half the frame, 12° off its face, a little off centre, from a spot with a clear line of sight.
  - A carrier shows its page whenever it is in view.
  - What stands in front of the face is drawn over the words (occlusion layer).
- **Prevention (scene):**
  - Give a page of words a carrier that is big in the world: a billboard, a facade screen, a station display, a large notice board (`references/look.md`, Text in the scene).
  - Leave the space in front of it empty.
  - Do not return your own close-up `view` for a carrier page.
- **Check:** `carrier` fails a page whose words cover more than half the frame or are more than 8% hidden by something in front.

## A ring of stations crowds or crops the next one

- **Seen as:** on a tower with several modules per ring, the neighbouring module sits half cut at the right edge or crowds the subject, and the trunk cuts through the frame.
- **Why:** once the camera is more than about 40° off a station's front, both ring neighbours swing to the same side of the screen.
- **Prevention:** put stations on the same ring 180° apart, so the other one falls outside the frame together with the trunk. Stand the camera 55–65° off the station's front, and turn the station's content toward the camera by a bit more than half that, so screens don't read edge-on.
- **Check:** look at the samples; `clear` catches only text over the subject, not a crowded frame.

## Coloured speckles that flicker (seen only on real GPUs)

- **Seen as:** pink, green and blue single-pixel dots around lamps, visible on a Retina Mac but absent from headless screenshots.
- **Why, cause 1: a canvas gradient on a transparent canvas, used as a texture.**
  - Browsers dither gradients per channel.
  - Un-premultiplying the faint outer ring turns that dither into saturated colours.
  - Texture filtering spreads them onto brighter neighbours.
- **Why, cause 2: `pow(x, y)` in GLSL with a base that can be negative.** It is undefined, and Apple GPUs return NaN.
- **Prevention:**
  - Use `api.glow` or `api.radialTex(stops)` for halos, light pools and soft shadows. Both are alpha-only and generated pixel by pixel.
  - Tint them with the material colour.
  - In GLSL, square with `x*x`, and wrap a `pow` base in `max(…, 0.0)`, `abs()` or `clamp()`.
  - Clamp emissive colours to 1 or less.
- **Check:**
  - `lint.mjs` refuses `pow(` with an unguarded subtracted base, and warns on transparent gradient stops.
  - `verify.mjs --dpr 2 --headed` on a real GPU before delivery.

## The subject hides behind a card

- **Seen as:** a page about solar power showing a tree, with the panels behind the text card. Or a lighthouse behind the third card.
- **Why:** the camera was framed for the landmark's position, not for the text, which sits differently on every page. Build steps reveal more text later.
- **Prevention:**
  - Return `subject: {x, y, z, r}` from `view(at)`.
  - Keep `fx` at about 0.72–0.78.
  - Narrow a card only through layout (width), never through words.
- **Check:** `clear` reveals every build step and measures how much of the subject's screen rect the text covers.

## A callout stays a flat card

- **Seen as:** three lineage cards on a tower page sitting flat in a column, with no leader lines, while the page before has its pins. Or a row of cards with arrows whose cards jump about.
- **Why:** the name in `data-at` was never registered (the scene skipped it, or a typo), so the engine left the card flat. Or the callouts sat inside a row of cards or a list, whose layout fights the engine's placement.
- **Prevention:**
  - Use only the names the scene registers. Each scene file lists them in its header, and `__3deckAnchor.points` / `.surfaces` list them at run time.
  - In a scene, register every point the deck uses. Don't hide a registration behind a condition that is false for the module that offers it.
  - One element per object, directly in the `<section>`; no wrapper, no arrows between callouts.
- **Check:** `place` fails a name the scene did not register and a nested `data-on` / `data-at`, and names the slide.

## The camera snaps at the end of a move

- **Seen as:** a notice page that the engine framed from 2.7 m settled at 4 m in screenshots; in playback the camera flew to 4 m and then jumped closer when the move ended.
- **Why:** the scene's `travel()` clamped the distance with `Math.max(4, …)`, so at `t = 1` it was not on the next slide's view, and the engine applied that view at once.
- **Prevention:**
  - Inside `travel()`, clamp only between the two ends: `Math.max(Math.min(4, a.d, b.d), …)`. Lifts and swings must return to 0 at both ends.
  - The engine blends any gap away over the first and last 15% of the move.
- **Check:** the engine warns once per view (`travel(a, b, 1) is not on the view it should end on`), and `verify.mjs` lists engine warnings under "engine notes".

## The camera passes through a wall

- **Seen as:** a transition frame that is a facade, then uniform darkness. This was rain, cover → page 2.
- **Why:** the default travel swings yaw and distance, and on a street or in a room that arc cuts through buildings or furniture.
- **Prevention:** give the scene a `travel(a, b, t, base)` that keeps the camera in free space, e.g. a straight line between two camera positions in the street, lifted on long hops.
- **Check:** `path` samples every zone-to-zone move and flags flat or jumping frames.

## A wall item is invisible

- **Seen as:** a menu board and a wall lamp placed "on the wall" that never showed; from close up the wall was a plain dark slab.
- **Why:** the shopfront had a ground-floor plate standing 0.3 m proud of the facade. The item's back plane (x = wall) was inside the plate.
- **Prevention:** mount wall items on the front-most plane of the wall at that height (the plate's face below the plate's top, the facade above it). When a page is anchored to the item (`data-on`), look at the slide before trusting it: a surface view is a close-up that shows what the wide shot hid.
- **Check:** screenshot the anchored slides.

## The landmark doesn't read as what the slide is about

- **Seen as:** solar panels that looked like low tables; five tower stations that were the same ring and box.
- **Why:** objects improvised from boxes without their defining features, such as the tilt, the cell grid and the frame of a solar panel.
- **Prevention:**
  - Use kit elements (`api.kit`).
  - Give every zone its own landmark through `mark`.
  - The page that talks about X must show X as the subject, large enough to recognise: about a quarter of the frame.
- **Check:** no machine check. In step 4 (samples), ask the user explicitly: "Does each zone's landmark read as its topic?"

## Lights that look wrong

- **Seen as:** a street lamp drawn as a black slab with a blob under it, or light pools stronger than the lamp.
- **Why:** each scene invented its own fixture and its own brightness.
- **Prevention:** `kit.build('lamp', …)`. It gives a housing, a lit lens, a halo and a ground pool from one formula, and real `PointLight`s within `kit.lightBudget`.
- **Check:** look at the samples, and use `--dpr 2`.

## Facts that aren't true

- **Seen as:** "they are the farthest we have gone" for both Voyagers, which is only certain for Voyager 1. "Juno flies over Jupiter's poles", whose current mission status is uncertain.
- **Why:** content written from memory.
- **Prevention:**
  - When you write or rewrite deck text (step 0 from an outline), state only what you are sure of.
  - Prefer dated past events to present-tense status claims.
  - Ask the user to confirm facts you are unsure of. Never "fix" the user's own words: they are frozen from step 1.
- **Check:** none. Say in the step-6 report which facts you could not verify.

## Something loads from the network

- **Seen as:** a web font, a CDN script, or a texture loaded by URL, so the deck breaks offline or in a single-file share.
- **Prevention:** draw textures on canvases. Use system fonts. Embed anything else next to the deck so `build.mjs` inlines it.
- **Check:** `build.mjs` refuses network and missing references. `lint.mjs` refuses loaders, `fetch` and `XMLHttpRequest` in scenes. The `single` check watches requests while the deck plays.
