# Scene contract

A scene is one JS file. The build places it after three.js and `runtime.js` and before `stage.js`. It does one thing: register `window.D3SCENE`.

```js
window.D3SCENE = function (THREE, api) {
  // 1. build the world into api.scene
  // 2. say where the camera stands for each slide
  return {
    view: function (at) { return { x, y, z, d, yaw, pitch, fx }; },   // required
    travel: function (a, b, t, base) { return state; },               // optional: a custom path between two slides
    tick: function (dt, time, cam, moving) { return false; },         // optional: per-frame animation
    cuts: true                                                        // optional: the talk hops between separate places on purpose
  };
};
```

`stage.js` owns:
- the renderer, camera interpolation and transition timing
- the zone rail
- the no-WebGL fallback and the `M` motion key

A scene never starts its own `requestAnimationFrame` and never touches the slide DOM.

## What `api` provides

| Field | Meaning |
| --- | --- |
| `THREE` | three.js r149, global build. There is no `examples/jsm`: no EffectComposer, OrbitControls, GLTFLoader or RoundedBoxGeometry. Write what you need |
| `scene` / `camera` / `renderer` | Already created. A scene may change `scene.background`, `scene.fog`, `renderer.toneMapping`, `renderer.shadowMap` and `renderer.outputEncoding` |
| `zones` | `[{index, label, chapters, slots, mark}]`, where `slots` is the number of pages in the zone. The order is the one the user settled in wizard step 3: zone 0 is the base, i.e. the lowest, nearest or first place reached. `mark` is an optional hint from the config for which landmark this zone gets |
| `at` | where each slide stands (below) |
| `look` | `{bg, accent, accent2, dim}` from the config's `look`. Take the scene's key colours from here, so a brand colour change needs no code |
| `cfg` | the whole runtime config (`zones`, `look`, `variant`) |
| `rnd(seed)` | a seeded random generator. Use it for every random number, so every build draws the same picture and screenshots can be compared |
| `glowTex` | a radial gradient texture |
| `glow(color, size, opacity)` | an additive halo sprite. The cheapest way to make a line or node glow |
| `lineMat(color, opacity)` | an additive line material |
| `segments(pts, mat)` | many line segments from one flat array `[x0,y0,z0, x1,y1,z1, …]`. Far cheaper than many `Line` objects |
| `label(text, opt)` | a text sprite for signs. `opt: {height, px, color, frame, opacity, fog}` |

## `at`: where each slide stands

```js
{ kind: 'cover', index: 0 }
{ kind: 'page', index: 3, zone: 1, slot: 0, slots: 2, chapter: 'Approach' }
{ kind: 'page', index: 9, zone: -1, slot: 0, slots: 1 }   // a chapter not placed in any zone
{ kind: 'end', index: 12 }
```

`view(at)` must handle all four, including `zone: -1`: return a safe default shot.

## Marks

When a scene has several landmark types, let the config pick them per zone with `mark`. When `mark` is empty or unknown, fall back to a default cycle. List the marks a scene understands in a comment at the top of the file; the wizard reads that list in step 4.

## Camera state

| Field | Meaning |
| --- | --- |
| `x, y, z` | the point the camera looks at |
| `d` | distance from that point |
| `yaw` | degrees around +Y; 0 puts the camera on +Z looking toward −Z |
| `pitch` | degrees of looking down at the point (positive = from above) |
| `fx` | where the point lands across the screen, 0–1; 0.5 is the centre |

`fx` is how a scene makes room for the text:
- Content text sits on the left and in the middle, so put the subject at `fx ≈ 0.70–0.76`.
- The cover title is on the left, so put the cover's subject on the right.

Compose every view for a 16:9 frame at `look.fov` (`api.frame` is `{ fov, aspect: 16/9 }`): that frame is the stage, where the words are, and `fx` is across the stage. On a window of another shape (21:9, 4:3) the engine shows the same picture on the stage and more of the scene round it, so a view composed beside its words stays composed on every screen. Do not read `window.innerWidth` or the camera's `aspect` to frame a view.

### `subject`: what the page is about (optional)

`view(at)` may also return `subject: { x, y, z, r }`: the world-space centre and radius of the thing this slide is about (the lighthouse, the panels, the door). It is not a camera field. The engine keeps it with the current view and projects it with the camera, including the `fx` offset, into a screen rectangle (`__3deck.subject()`, CSS pixels).

`verify.mjs` uses it for the `clear` check: on every slide, the text cards may cover at most 30% of that rectangle. A scene that returns no `subject` skips the check. Give `r` the size of the whole subject, not only its brightest part.

Stand close enough that the page's subject is a good part of the picture. The `frame` check fails a slide whose scene stands less than about a third of the frame's height: a row of small objects seen from far off on a dark or bare ground reads as an empty screen, however right the objects are. Bring `d` in, make the objects bigger, or give the place more around them (a floor with detail, walls, a skyline).

### How the camera moves

`stage.js` computes every transition:
- Distance is interpolated on a log scale, so a far-to-near move does not rush the last metres.
- When two slides look at points far apart (more than 0.6× the nearer distance), the camera pulls back, then pushes in. Both ends stay in frame because the look-at point and the distance move together.
- Duration follows distance and turn angle, between 0.7 and 2.8 s.
- The next slide's text starts rising when the move is about 60% done.

### Travel limits

The engine measures every move on the path itself, including a scene's `travel()`, and stretches the duration (never below the distance-based one) until the limits of the deck's pace hold. `look.camera` sets the pace:

| Pace | View turns at most | Camera moves at most | Longest flight |
| --- | --- | --- | --- |
| `gentle` (default) | 50°/s | 2.5 target-distances/s | 3.6 s |
| `lively` | 60°/s | 3 target-distances/s | 3.2 s |

In both, the target's place across the screen (`fx`) changes at most 0.6 screen widths per second. When a move would take longer than the longest flight, it does not fly: the picture fades out (250 ms), the camera jumps, and it fades in (350 ms) with a small push-in. With `M` off or reduced motion the camera always cuts. A scene's `travel()` should therefore stay smooth: no roll, no loops, no sudden turns, eased at both ends (call `base(a, b, t)` and adjust). Neighbouring pages of one chapter should be small moves; a half-turn between two pages of the same chapter will dissolve. The layout decides how often the camera has to turn: landmarks in a ring around a centre (an island, a plaza) need a big turn between every pair of zones and dissolve often, while landmarks along a route that the camera follows with a steady heading (a street, a valley, a tower seen from one side) keep flying. Prefer the second for a new scene: the tower stacks one module per page, each a page height above the last and a little further round, so every move is a short climb with a small turn; two modules side by side on one ring would need a half-turn and dissolve. A carrier (`data-on`) is shot from in front of it, so turn its face toward the side the cameras of the pages around it stand on: a screen that faces away makes every move to and from its page a big turn. Distance counts as much as the turn: stations 70 units apart along a line dissolve between every chapter, and the camera standing back to fit two far-apart things leaves the frame bare. `verify.mjs comfort` reports the numbers per slide pair, names every move that dissolves, and fails a deck where more than 60% of the page turns dissolve. A scene that hops between separate places on purpose (a map and its levels, where entering a level switches the scene) returns `cuts: true`, and the check then only reports them.

Write `travel` only when the default path is wrong: it would cut through a wall, should pass through a door, or should follow a rail. `travel(a, b, t, base)` gets both end states and progress 0–1; call `base(a, b, t)` for the default and adjust it.

## `tick(dt, time, cam, moving)`

Called every frame:
- `dt` is in seconds.
- `time` is accumulated seconds.
- `cam` is the current look-at state (for the camera's actual position, read `api.camera.position`).
- `moving` is true during a transition.

Use it for slow ambient motion: a breathing light, swaying grass, falling rain, drifting clouds, a car that rides with the camera.

**The motion rule: move things only through `api.motion` or `kit.walkPath`.** `api.motion.sway`, `bob`, `spin`, `breathe`, `pulse` and `along(obj, points, speed, { loop })` have clamped amplitudes and speeds (a pass along a route takes at least 6 s). Rotating or moving an object by hand inside `tick` is allowed but measured: the `calm` check names every such object, how far it moves on screen, and which call to use instead. Rotation through `api.motion.spin` is exempt from `calm`. Shader and particle motion is not a transform; keep it slow (edges move under about 0.5 units, periods over 8 s) and keep anything that blinks at a period of 3 s or more.

When motion is on, `stage.js` renders every frame. With `look.camera: "lively"` the camera also drifts slightly at rest; with the default `"gentle"` it stands still once it has arrived, so fine edges don't crawl. When motion is off (the `M` key or the system's reduced-motion setting), a frame renders only if `tick` returns `true`. So do not return `true` for decoration.

## Colour and shaders in r149

three.js r149 runs with colour management off (`ColorManagement.legacyMode = true`), while the stage outputs sRGB. Two things follow:
- Hex colours are taken as linear and come out lighter than written. Use `new THREE.Color(hex).convertSRGBToLinear()` when exact colours matter, and do the same for colours in your own shaders.
- A scene may instead set `renderer.outputEncoding = THREE.LinearEncoding` and use colours as written. Then texture colours (`CanvasTexture`, `api.label`) need matching treatment.

Pick one approach per scene and stick to it.

Custom `ShaderMaterial`s do not get fog or output encoding for free. Include the fog chunks and `<encodings_fragment>`, or compute both by hand.

For a sky dome that never gets closer, write `gl_Position = (projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0)).xyww;` in its vertex shader. Then no per-frame camera tracking is needed.

## Performance floor

- 60 fps on an ordinary laptop at 2× pixel ratio. Rough budget: under ~300 draw calls, under ~500k triangles.
- Anything repeated (grass, flowers, rain, stars, windows) goes in an `InstancedMesh`, `Points` or one merged `BufferGeometry`, never one `Mesh` each.
- Shadows only where a scene needs them (an interior): one shadow-casting light, a 1024–2048 map.
- Draw all textures on a canvas at load or compute them in a shader. Load nothing.

## Kit: standard elements and bounded motion

`api.kit` (from `engine/kit.js`, injected after `runtime.js`) is a library of elements that every scene can reuse: lamps, windows, solar arrays, trees, people and so on. `api.motion` is the engine's own ambient motion. Both are additive; a scene that ignores them behaves as before. `api.kit` is `null` if the file was not built in.

### API

```js
var lamp = api.kit.build('lamp', { variant: 'street', style: 'real', scale: 1, position: [x, 0, z], yaw: 90 });
api.scene.add(lamp);
var parts = api.kit.parts('tree', { kind: 'cone', height: 6 });   // [{ geometry, role, matrix, color, map, joint }]
var forest = api.kit.instanced('tree', { style: 'toon' }, [{ x: 4, z: 2, ry: 1.2, s: 1.1 }, ...]);
```

| Call | Returns |
| --- | --- |
| `kit.build(name, opts)` | a ready `THREE.Group`; `group.userData` holds `halo`, `pool`, `light`, `joints`, `surfaces` |
| `kit.parts(name, opts)` | `[{ geometry, role, matrix, color, map, joint }]` for scenes that merge their own meshes and draw their own outline (the toon pipeline). Geometries are shared; `matrix` carries position, rotation and scale. `color` is a hex hint; `map` is a texture for faces that carry one (solar cells, screens, signs). The array also has `.fx` (halo, pool and light descriptors) and `.surfaces` |
| `kit.instanced(name, opts, placements)` | a group of `InstancedMesh`, one per material bucket. `placements`: `{x, y, z, rx, ry, rz, s}` or `Matrix4`; `kit.matrices(list)` gives the matrices. Glow style draws faces only (no edge lines) |
| `kit.names` | `lamp window screen solarArray tree sign bench frame board book plaque sticky person turbine battery tank generator` |
| `kit.style` | the default style (`'glow'`); a scene sets it once |
| `kit.walkPath(person, points, speed, {loop})` | walks a person along `[[x,y,z], ...]`. `loop`: `'pingpong'` (default), `'loop'` or `false` (stop at the end; `onEnd(person)` is called) |

Common options: `style`, `scale`, `variant`, `position`, `yaw` (degrees), `materials` (`{ role: material }` overrides the default for that role), `outline: false` (toon). Units are metres and `scale` multiplies everything, for scenes built at another scale (tower uses large units). Elements stand on y = 0 and face +Z. Wall items start at their bottom edge (`window`, `sign`) or are centred (`frame`, `board`, `plaque`); their back sits on z = 0, so put the wall at z <= 0 or at the same plane.

Elements and their options:

| Element | Variants and options |
| --- | --- |
| `lamp` | `variant`: `street` (pole, arm, luminaire with a lit lens facing down), `wall` (bracket and shade), `desk` (base, arm, shade), `path` (bollard), `floor` (standing lamp with a lit drum shade; `height`, default 1.6), `pendant` (linear fixture on two cables from the ceiling; `height` of the ceiling 3.7, `drop` 1.1, `length` 1.9). `color`, `power`, `on: false`, `pool`, `light` |
| `window` | `w`, `h`, `lit`, `tone: 'warm'\|'cool'`, `curtains` (`true` or a colour), `figure`, `cols`, `rows`, `color`, `view` (true: clear glass only, no backing pane, so a scene behind the opening shows through; for interiors with a city or sky outside). Frame, mullions, sill, lintel |
| `screen` | `w`, `stand`, `content: 'dashboard'\|'chart'\|'doc'\|'blank'`, `color`, `color2` |
| `solarArray` | `rows`, `cols`, `tilt` (clamped to 30-35 degrees), `inverter`. Deep blue cell-grid faces (one cached canvas texture), aluminium frames, A-frame racks, inverter and cable |
| `tree` | `kind: 'round'\|'cone'\|'broad'`, `height`, `leaf`, `leaf2` |
| `sign` | `variant: 'post'\|'wall'`, `text`, `lit`, `h`, `fg`, `bg`. Text is drawn in the deck's font stack. `glow` (0-1, glow style only): brightness of the plate and lettering, default 1; about 0.5 gives a quiet outline plate. `base`: height of a post sign's bottom edge (default 1.9 m; 0.9 gives a park information board). With `surface` and no `text` the face is blank, `w` sets its width |
| `bench` | `length` |
| `frame` | `w`, `h`, `art: 'abstract'\|'blank'`, `seed`, `frameColor` |
| `board` | `w`, `h`. Whiteboard with tray and markers |
| `sticky` | A cluster of sticky notes, flat on a wall or glass (back on z = 0): `n` (12), `cols` (4), `size` (0.1 m), `seed`, `colors`. Pin a `data-at` callout on it with `api.point` |
| `plaque` | `w`, `h`. Metal plate with rim and screws |
| `book` | `w`, `h`, `open` (0-1), `coverColor`. `group.open(t)` swings the cover about the spine |
| `turbine` | Wind turbine: tapered tower with a door, nacelle, hub, spinner and three blades on `group.rotor` (joint `rotor`, about +Z), and a nameplate on legs in front. `height` (hub height, default 12), `blade`, `spin` (rad/s, negative = clockwise seen from the front; or call `api.motion.spin(g.rotor, {axis: 'z', speed: -0.8})`), `stripe`, `plate: false`, `plateW`, `plateH`, `plateZ`, `plateY` (raise it, hung on the tower), `plateX` (move it sideways, on legs), `surface` (name of the `plaque` surface; light metal face, so the plaque skin's dark text reads) |
| `battery` | Storage cabinet: doors, vents, a status strip of charge bars, conduit and a soft green halo. `w`, `h`, `d`, `level` (0-1, how many bars are lit). |
| `tank` | Hill tank on four braced legs: banded body, dome lid, level gauge, ladder, and a pipe that runs down and away (`pipe: false` to omit). `radius`, `height`, `legs` (leg height). |
| `generator` | Backup generator: orange body in a tube frame with an exhaust, a small panel and indicator lights. `w`. |
| `person` | `pose: 'stand'\|'sit'\|'walk'\|'point'\|'umbrella'`, `variant: 'astronaut'`, `seat` (seat height for `sit`), `target` (`[x,y,z]` for `point`), `seed`, `shirt`, `pants`, `skin`, `hair`, `speed`, `umbrella` (colour), `walk: true` (an umbrella person gets swinging legs under `kit.walkPath`). About 1.75 m, simple primitives; clothes come from a muted palette via `api.rnd(seed)` |

Factory, warehouse and dock elements come in a pack (`kit-industry.js`). `build.mjs` bundles it only when the scene calls one of them with the name written out, `kit.build('conveyor', ...)` (also `kit.parts`, `kit.instanced`); a name held in a variable is not seen, and the call then stops on an unknown element. They take the common options and every style:

| Element | Options |
| --- | --- |
| `conveyor` | A belt conveyor on legs along x, a drive motor, an e-stop. `len` (3), `w` (belt width, 0.6), `h` (belt top, 0.85), `goods: 'box'\|'part'\|'none'`, `gap` (between goods, 0.9) |
| `machine` | A machining cell: a sliding door with a window, a control panel on an arm, a stack light. `w` (1.8), `h` (2.1), `d` (1.5), `status: 'run'\|'wait'\|'stop'` (green, amber, red). `tunnel: true`: a hood over a conveyor instead, open at both ends behind strip curtains (`belt`, the belt top, 0.85) |
| `robot` | A six-axis arm on a pedestal, reaching toward +Z. `reach` (1.3; the tool ends about 1.2 m up and 0.85 m out, over a belt in front), `pose: 'reach'\|'up'`, `color` |
| `rack` | Pallet racking, blue uprights and orange beams, pallets of cartons on each level. `bays` (2, 2.7 m each), `levels` (3, counting the floor), `fill` (0-1, 0.75). About 1.1 m deep |
| `pallet` | A wooden pallet with cartons. `layers` (2), `wrap` (true: stretch film), `load: false` for an empty pallet |
| `forklift` | A counterbalance forklift, forks toward +Z, an amber beacon. `load` (a pallet on the forks), `lift` (fork height, 0.15), `color` |
| `truck` | A box truck, about 7.6 m: the cab toward +Z, loading doors at -Z. `open` (doors swung back, cartons inside, a light in the box), `color`, `stripe` |
| `workbench` | A steel bench with a pegboard and a light bar. `w` (1.6), `kind: 'assembly'\|'inspect'` (bins on a rail and a driver; or a surface plate, a dial gauge, a magnifier and a measuring screen) |
| `bin` | An open plastic tote, 0.6 x 0.4 x 0.3. `color` (blue; red for rejects), `label`, `w`, `d`, `h` |
| `cart` | A picking trolley, two shelves of bins, a push handle at -X. `bins` (3 a shelf) |

A thing the kit lacks (an analyser, a scanner, a kiosk, a tank) is composed from a body and parts: `api.kit.compose({ name, body, w, h, d, color, parts, plate, position, yaw, style })` returns a group and registers `api.point(name)`, `name.<part>` and `name.plate` (`compose.md`). `build.mjs` bundles that pack when the scene writes `kit.compose(`.

### Content surfaces

An element that can carry slide content takes `surface: '<name>'` (`frame`, `board`, `book`, `screen`, `plaque`, `sign`). It then draws a blank face and registers a rectangle through `api.surface(name, object3D, { w, h, kind })` (skipped when `api.surface` does not exist). The rectangle is centred in the object's local space and faces +Z. `kind` is `frame`, `board`, `screen`, `plaque` or `paper`. A book registers two page surfaces, `<name>.L` and `<name>.R`, each with `reveal(t)` that calls `book.open(t)`.

### Roles and styles

Every part has a `role`: `body`, `frame`, `glass`, `emit`, `dark` or `accent`. `build` merges parts per role class (solid, glass, emit, textured), so an element costs a few draw calls. Passing `materials[role]` splits that role out with your material.

| Style | Look |
| --- | --- |
| `glow` | the engineering look: translucent faces, thin edge lines in `look.accent` / `look.dim` / `look.accent2`, additive halos. Part colour hints are ignored except for emissive parts. On a dark background the stage adds bloom (see below) |
| `real` | standard lit materials; colours as written (converted to linear when the output is sRGB). Each role has its own finish in one draw call: `body` satin paint, `frame` brushed metal, `dark` rubber and powder coat, `accent` gloss, `glass` clear, textured faces a glass cover. A studio light probe drawn once (`kit.env()`) gives reflections only: the scene's own lights still set how bright things are. Box parts get rounded edges at their real size (up to 2 cm) |
| `toon` | `MeshToonMaterial` with a 4-step ramp, and a screen-space outline hull per element; box parts get the same rounded edges. Scenes with their own toon pipeline use `kit.parts` instead |

People in glow style are wireframe silhouettes. In toon style the colours are flat bands with outlines; in real style they are satin.

**Standing on the ground.** `group.userData.feet` lists the footprint `[x0, z0, x1, z1, height]` of every part that reaches the element's own y = 0. `kit.contact(list)` turns footprints in world metres (`[{ x, z, w, d, h, yaw }]`) into one mesh of contact shadows: dark where a thing meets the ground and eased out over a border that grows with it (a few cm under a chair leg, a hand's width round a cabinet). The `space` scene does this for every part and element on its floor; a scene of your own can do the same after placing its elements. `kit.probe(material)` puts the light probe on a standard material of your own.

**Bloom.** `api.bloom = { strength: 0.5, threshold: 0.55 }` adds a soft halo round bright, coloured pixels (accent lines, lamps), less round white and grey ones. It is on by default for the glow style on a dark background, and, weaker (`{ strength: 0.3, threshold: 0.7 }`), in a `space` room at night or dusk; set it to an object to turn it on elsewhere, or to `null` to turn it off. The picture itself is drawn as before and the halo is added over it, so nothing else changes. WebGL 2 only.

### Lighting logic (the same for every light)

A lit fixture is a housing, an emissive lens or face (`emit` role, colour clamped to 1, `toneMapped: false`), a soft halo sprite, optionally a ground pool, and optionally a real light. All sizes come from one `power` value through `kit.light`:

| Formula | |
| --- | --- |
| halo size | `1.4 * sqrt(power) * scale` metres; opacity `clamp(0.28 + 0.07 * power, 0.3, 0.55)` |
| ground pool | additive radial decal; radius `0.9 * sqrt(power) * (0.6 + 0.35 * height) * scale`, opacity `clamp(0.32 * sqrt(power) / (1 + 0.18 * height), 0.08, 0.5)` |
| real light | `PointLight`, intensity `0.9 * sqrt(power)`, distance `9 * sqrt(power) * scale`, decay 2 |

Real lights are rationed: `kit.lightBudget` (`max` 6 by default, `used`, `reset()`). `real` style asks for one per fixture, `glow` and `toon` only when `light: true`. Past the budget, a fixture is lit by its halo and pool alone. Halo and pool textures are smooth falloffs drawn once; there are no particles, no noise or dither on anything emissive, and nothing glows at sub-pixel size. Halos share materials per colour and opacity, so a `pulse` on one halo material breathes every lamp of that colour together.

### Motion clamps

`api.motion` owns ambient motion, so that every scene has the same limits. Helpers return `{ stop() }`; `stage.js` ticks them. They freeze when motion is off (the `M` key or reduced motion), and nothing ticks while the page is hidden.

| Helper | Clamp |
| --- | --- |
| `sway(obj, {axis, amp, speed})` | amp <= 0.03 rad, speed <= 0.6 rad/s. `axis` may be `'xz'` |
| `bob(obj, {amp, speed, size})` | amp <= 2 % of the object's size (its bounding box, or `size`), speed <= 0.6 rad/s |
| `spin(obj, {axis, speed})` | speed <= 1.2 rad/s |
| `pulse(material, {amp, period})` | relative opacity amp <= 0.15, period >= 3 s |
| `breathe(obj, {amp, speed})` | scale change <= 1 % |
| `each(fn, rest)` | `fn(dt, motionTime)` runs while motion is on; `rest()` runs once when motion goes off |

A request past a clamp is capped and logged once with `console.info`, never a warning or an error. People who walk (`pose: 'walk'`, `kit.walkPath`) use a fixed limb swing of 0.35 rad and a speed of at most 1 m/s (times the figure's scale); on `M` off the limbs return to the rest pose and the figure stops.

## Surfaces and points: slide content in the scene

A scene offers places in the world for slide text. The flat deck asks for them with `data-on="<surface>"` (the object displays the words) and `data-at="<point>"` (the words describe the object); see `deck-format.md` for which to use. A scene that registers neither is unaffected.

### `api.surface(name, object3D, opts)`

```js
if (api.surface) api.surface('painting', mesh, { w: 3.8, h: 2.8, kind: 'frame', tone: 'light', reveal: function (t) { /* 0..1 */ } });
```

| Option | Meaning |
| --- | --- |
| `name` | Looked up globally, so names are unique across the scene. The deck's `data-on` uses the same string |
| `object3D` | The rectangle is centred in this object's local space, faces +Z, with +Y up. Any parent may move or rotate; the engine reads the world matrix every frame |
| `w`, `h` | The rectangle's size in the object's local units |
| `kind` | `frame`, `book`, `paper`, `board`, `screen`, `plaque` or `sign`. It picks the default skin: `paper` (a sheet, for frames), `page` (ink only, for book and paper), `board`, `screen`, `plaque` |
| `tone` | Optional, `'light'` or `'dark'`: the colour of the face, which decides the ink. Without it the engine reads the face: it casts a ray at the surface and takes the colour of what it hits (texture, vertex colour or material), and falls back to the kind. Give `tone` when the face is a shader or the ray cannot hit it |
| `reveal(t)` | Optional. The surface's own animation, `t` from 0 (closed) to 1 (shown). The engine drives it by travel progress: it opens over the last two thirds of the move onto the slide and closes over the first part of the move off it. The content appears once `t` is high, so a cover that has not opened hides nothing |
| `offset` | Optional `[dx, dy, dz]` in world units: nudges the look-at point of the engine's own shot (the surface stays where it is; the content stays on it) |
| `shade` | Optional `true`: the words are painted straight on a mid-tone ground (a lawn), and the engine sets them on a slate slab with a hairline edge so light letters stay legible (`verify contrast`). The space's `floor` on a lawn sets it |
| `shot` | Optional `{ fill, yaw, pitch, eye, fx, keep, with }`, each optional: how the engine shoots this surface. `fill` is the share of the frame it fills (default 0.5), `yaw` the angle off its face in degrees (default: the engine tries ±12, ±6 and 0), `pitch` degrees added to the face's own (default 3), `eye` a camera height in world units instead of `pitch` (for a billboard you look up at), `fx` where its centre sits across the screen, `keep` for words lying on the floor: a world point `[x, y, z]` (the top of the thing standing behind them) that stays in the frame (`space` sets it); `with`: the things the page is about, each as `[x, y, z, r]` or a box `[x, y, z, half width, half height]` in world space: the engine keeps one of them in the picture beside the words (turning up to 24 degrees, the words to one side, standing back while the text stays readable), and `verify carrier` checks it (`space` sets it for every carrier from its station) |

Two surfaces named `<name>.L` and `<name>.R` (the kit's book does this) also make `<name>` available as the whole spread, in the plane of the right page.

What the engine does for an anchored slide:
- **Camera: the carrier in its surroundings.** The page is a thing in the world, so the shot shows the world around it. The surface fills half the frame (height, or width for a wide surface), more (up to 80%) only when its smallest text would otherwise come out under 16 px. The camera stands 12° off the face, with the surface a little off centre so the scene beside it shows. It tries that angle on both sides, then 8° and face-on, then closer, and takes the first position from which nothing opaque stands between the face and the camera (the carrier's own kit element does not count). Pitch follows the face plus 3°, or comes from `shot.eye`. Pitch is capped at 80°. Travel uses the normal path. The view carries `subject` (`{x, y, z, r}`, the surface).
- **Always on.** A carrier shows its page whenever it is in view, whichever slide is on: on the way to the next stop the camera passes the bus-stop screen, and it already shows its notice. Far away, the words fade into the fog with the object. When the page's own slide comes on, words that were already visible stay; otherwise they fade in with the move. The slide's other elements (a floating note, the footer) appear and fade as usual.
- **In front of the words.** Whatever stands in front of the face is drawn over the words: rain, a post, a passer-by, glass. Before each frame the engine renders the scene once more inside the carriers' screen areas, with each text area as a mask that leaves the pixels transparent, and lays the result over the words (`#d3-fg`). The `carrier` check fails a page when more than 8% of its words are hidden, or when its words cover more than half the frame (a flat slide in a frame).
- **Override.** `view(at)` is called with `at.surface` (the name) and `at.auto` (the engine's view). To take over, return a view that carries `surface: at.surface`; any other return value is ignored for that slide. For example `return Object.assign({}, at.auto, { surface: at.surface, d: at.auto.d * 1.2 })`.
- **Fit.** The content is reflowed to the surface's aspect and fitted (see `deck-format.md`). A panel with a width of its own (a list at `width:720px`) gives way when the words would otherwise sit as a strip across the face and letting go makes them clearly larger. `__3deckAnchor.items()` reports each element's `surface`, `tone`, `minPx` (the smallest settled text at 720p), `promoted` (a page moved to the spread) and `loose` (its panel widths gave way). The `carrier` check fails a page whose words reach down less than half the face or cover less than 30% of it: a short page on a big board. Give such a page a smaller carrier (a sign, a poster, a plaque).

### `api.point(name, target, opts)`

```js
if (api.point) {
  api.point('inlet', new THREE.Vector3(-4, 0.4, 2), { r: 0.7 });          // a fixed position
  api.point('bee', beeMesh, { r: 0.25 });                                  // follows the object's world position
  api.point('pipe', pipeMesh, { at: [0, 0.8, 0.12], r: 0.5 });            // a point in the object's local space
}
```

| Option | Meaning |
| --- | --- |
| `target` | A `Vector3` (world space) or an `Object3D` (the pin follows it, also while it moves) |
| `at` | With an object: `[x, y, z]` in its local space (default: its origin) |
| `r` | How big the pinned thing is, in world units (default 0.6). It sets how close the camera comes, how far from the point the pointer still picks it (at least 28 px on screen), and the circle every label keeps clear of: a label stands beside its thing, never on it or on another pinned thing. Give the thing's real size; pin a person above the head (where words come from), not on the face |

For a slide whose `data-at` elements point at these:
- **Camera.** The engine frames all the slide's points with room for the labels, in the band below the slide's title (each point and its `r` within 60% of that band's half-height and of half the width), `fx` 0.5. The angle comes from your `view(at)` (its `yaw` and `pitch`); the target and distance are the engine's. `at.points` lists the point names and `at.frame` is their bounding sphere `{x, y, z, r}`, so `view` may use them. The view carries that sphere as `subject`.
- **Override.** Return a view that carries `points: at.points` to take over the whole shot.
- **Mixed slides.** A slide with both `data-on` and `data-at` is framed on the surface, widened until the points are in view.
- **Limits.** Labels are DOM, drawn over the canvas: an object in front of a point does not hide its pin or label. Keep the line of sight clear.

### Both

- **Per frame.** `api.onFrame` is a list of callbacks `(dt, cam, moving, progress)`; return `true` to force a render when motion is off.
- **Hidden when.** A surface's content is hidden when the surface faces away, is off screen or under about 4% of the frame; a callout when its point is behind the camera or off screen, its slide's pins are small on screen, or its slide is off (labels fade and their leaders draw back to the pin as the slide leaves).

## Cues: the deck's words drive the scene

```js
// route 0..4: the water's route lights up stop by stop
var cue = api.cue && api.cue('route', function (level, target) {
  stops.forEach(function (m, s) { m.uniforms.uFill.value = Math.max(0, Math.min(1, level - s)); });
}, { rate: 1.4 });
```

A deck element with `data-cue="route:3"` sets the cue's target while it shows (deck-format.md). The engine moves `level` linearly toward the target (`rate` units per second, default 1.5; at once with motion off) and calls `fn(level, target)` on every frame while it changes, then stops calling. A name the slide does not show goes back to 0, so **level 0 must be the scene as built**. The handle returned has `level()` and `target()` for a scene `tick` that needs them.

- **Name and range.** Pick names for what the words talk about (`storm`, `route`, `solar`), document each in the scene's file header with its range and what each value shows. Negative values are fine (`storm` −1 is a drizzle).
- **What a cue may change.** Uniforms, opacities, visibility, colours, a light's intensity: the state of things already in the scene. Build everything at load; a cue never creates objects or loads anything.
- **Motion.** A cue that sets something moving (beads of current along a cable) moves it with `api.motion.each`, so M and reduced motion freeze it, and tags its group `userData.d3motion = 'cue'` so verify `calm` does not count it. Shader flow along a thin line is small motion (`// lint: small`).
- **Points as cues.** Every point is already a cue: `data-cue="rotor"` lights a beacon on it and frames it. Register a cue of your own only for a change that is more than marking a thing.
- **Readable at rest.** The change must read in a still frame (brighter, denser, lit) and must not be the only place the information lives: the words on the slide say it too.

## Don't

- Load external models, textures, fonts or network resources. The result must play offline.
- Copy third-party code. Borrow ideas, write the code.
- Put paragraphs of text into the world. Signs carry a chapter name, a few words.
- Let the subject sit under the text. Take screenshots and check that the text area is quiet.
