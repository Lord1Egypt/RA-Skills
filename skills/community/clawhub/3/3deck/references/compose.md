# Compose: a thing the catalog does not have

A page talks about an analyser, a centrifuge, a CT scanner, a ticket kiosk, a tank or a control console, and neither the space catalog (`space.md`) nor the kit (`scene-contract.md`) has it. Describe it instead: a **body** for its overall shape, the few **parts** that say what it is, and a **nameplate**. The engine does the 3D. It sizes each part, puts it on the right face, keeps parts clear of each other, bends a plate round a curved side and registers a point on every part the deck may pin a callout to.

Use the catalog item or kit element when one fits; compose only what is missing.

## In a space: item `thing`

```json
{ "type": "thing", "name": "analyser", "body": "cabinet", "w": 1.4, "h": 1.7, "plate": "上机检测",
  "parts": [ { "type": "screen" }, { "type": "slot", "name": "inlet" }, { "type": "tray" },
             { "type": "panel" }, { "type": "lights", "status": "run" }, { "type": "vent" } ] }
```

It stands against the back wall (slot `side`); `"slot": "front"` stands it in the room in front of the wall items. Points:

- `analyser`: the thing
- `analyser.<name>` for each part with a `name` (`analyser.inlet`)
- `analyser.<type>` for a part without a name that is the only one of its type (`analyser.screen`, `analyser.lights`); with two screens, name them
- `analyser.plate` when it has a plate

`node scripts/build.mjs 3deck.json --names` lists them. The deck carries the compose parts (about 30 KB) only when a station has a thing.

## In a scene of your own: `kit.compose`

```js
var an = api.kit.compose({ name: 'analyser', body: 'cabinet', w: 1.4, h: 1.7, plate: '上机检测', style: 'real',
  parts: [{ type: 'screen' }, { type: 'slot', name: 'inlet' }, { type: 'lights', status: 'run' }],
  position: [2, 0, -1], yaw: 0 });
```

It returns a `THREE.Group` standing on y = 0 with its front toward +Z, and registers the same points through `api.point`. `build.mjs` bundles the pack when the scene writes `kit.compose(` (and a pack whose element a part names, `kit: 'robot'`).

## The recipe

1. **Pick the body** by the thing's outline:

   | Body | Default w × h × d (m) | Looks like | For |
   | --- | --- | --- | --- |
   | `box` | 0.8 × 1.0 × 0.6 | a plain block | a benchtop instrument, a centrifuge, a printer, a kiosk (tall and narrow) |
   | `cabinet` | 0.8 × 1.8 × 0.6 | a tall cabinet on a plinth, a top rim, door seams | an analyser, a fridge, a server cabinet, a control cabinet |
   | `console` | 1.4 × 1.1 × 0.8 | a desk with a sloping top and a back shelf | a control desk, a reception counter, a mixing desk |
   | `cylinder` | 0.8 × 1.6 × 0.8 | an upright round vessel with bands | a tank, a reactor, a column, a silo, a water heater |
   | `drum` | 1.8 × 1.1 | a horizontal round vessel on two saddles | a pressure vessel, a fermenter, a boiler, a mixer drum |
   | `ring` | 2.0 high | a ring on a base, its bore lit | a CT or MRI scanner, an arch, a gate |
   | `dome` | 1.6 × 1.6 × 1.6 | a round base under a dome | a radar, an observatory, a hood, a fountain |
   | `frame` | 1.2 × 2.0 × 0.6 | an open frame with shelves (`shelves`, 3) | a sample rack, a server rack, a shelving unit |
   | `table` | 1.4 × 0.9 × 0.7 | a table on four legs with a bottom shelf | a lab bench, a reception table, a workstation |

   Give real sizes in metres (`w`, `h`, `d`): a benchtop instrument is 0.5–0.9 m wide, a floor-standing one 1.2–1.8 m, a kiosk 0.5–0.7 m wide and 1.5–1.8 m tall. `color` is the body's paint (light grey `#d9dcdf` by default; `#eef1f3` for lab white, `#5b6b7a` for painted steel).

2. **List the parts that say what it is**, two to six, and leave out `at`. The engine places each type where it belongs and keeps it clear of what is already there:

   | Part | What it is | Where it goes without `at` | Options |
   | --- | --- | --- | --- |
   | `screen` | a lit display in a bezel | front, upper middle (console: on the back shelf; table: on the top) | `w`, `h`, `content`: `dashboard` / `chart` / `doc` / `blank`, `color`, `color2` |
   | `window` | a glazed viewing window | front, middle | `w`, `h` |
   | `door` | door seams and a handle | front, from the floor up | `w`, `h` |
   | `panel` | a control panel: a small screen and three buttons | front, right (console: on the slope) | `w`, `h` |
   | `lights` | a stack light, one lamp lit | top, back right | `status`: `run` (green), `wait` (amber), `stop` (red) |
   | `lamp` | a small round indicator | front, top corner | `color` |
   | `slot` | a dark opening with a lip: an inlet, a card slot, a ticket slot | front, middle | `w`, `h` |
   | `tray` | a pull-out tray | front, under the middle | `w`, `d` |
   | `vent` | louvres | front, low | `w`, `h` |
   | `handle` | a bar handle | front, right edge | `h` |
   | `stripe` | a coloured band across the face (round all the way on a round body) | front, low | `h`, `color` |
   | `label` | a small light sticker | front, upper left | `w`, `h`, `color` |
   | `box`, `cylinder`, `sphere` | a block, a drum (`up: true` stands it upright), a ball | on the top | `w`, `h`, `d`, `color` |
   | `pipe` | a pipe out of the side, bent down to the floor (`down: false` stops it at the bend) | right side, high | `len`, `w` (bore), `color` |
   | `wheels` | four castors under the body | under it | |
   | `kit: '<element>'` | a kit element: `bin`, `sign`, `lamp`, `person` (standing), `robot`, `conveyor`, … | on the floor against the front (on top with `face: "top"`) | that element's options, `yaw` |

   Several of one type without `at` (two screens) share the face side by side, each made narrow enough to fit.

3. **Name the parts the pages talk about** (`"name": "inlet"`), and give a **plate** with words the deck already uses. Best is the thing's own name as the slides write it (`离心机`, `生化分析仪`): the plate is what tells a viewer what the thing is. Failing that, use the station or step name. A plate goes high on the front, or lower where parts took that band; on a round body it bends with the side. Nameplates are words on the scene; do not invent new ones without asking the author.

## Overrides

- `face`: `front`, `back`, `left`, `right` or `top`.
- `at: [u, v]`, both from 0 to 1. On a side, u runs left to right as you face that side and v runs from the floor to the top of the body. On the top, u runs left to right and v from back to front. A part with `at` goes exactly there, and the engine notes it when it overlaps another part.
- `out`: metres to stand the part off the face (a screen on an arm).
- `plate: { "text": "...", "face": "left", "at": [0.5, 0.8] }` moves the plate; `fg`, `bg` recolour it.

## Examples

```json
{ "type": "thing", "name": "centrifuge", "body": "box", "w": 0.7, "h": 0.9, "d": 0.6, "slot": "front", "plate": "前处理",
  "parts": [ { "type": "cylinder", "name": "lid", "face": "top", "up": true, "w": 0.5, "h": 0.06, "color": "#9fc4e0" },
             { "type": "screen", "w": 0.26 }, { "type": "panel" } ] }

{ "type": "thing", "name": "ct", "body": "ring", "h": 2.0, "plate": "CT",
  "parts": [ { "type": "panel" }, { "type": "box", "name": "bed", "face": "front", "at": [0.5, 0.25], "w": 0.6, "h": 0.12, "d": 1.6, "color": "#e8ecef" } ] }

{ "type": "thing", "name": "kiosk", "body": "box", "w": 0.6, "h": 1.6, "d": 0.45, "plate": "自助取号",
  "parts": [ { "type": "screen", "w": 0.42 }, { "type": "slot", "name": "ticket" }, { "type": "lamp" }, { "type": "stripe" } ] }

{ "type": "thing", "name": "tank", "body": "cylinder", "w": 1.1, "h": 2.4, "plate": "原料罐 A",
  "parts": [ { "type": "pipe", "len": 0.4 }, { "type": "screen" }, { "type": "panel" }, { "type": "stripe" }, { "type": "lights", "status": "wait" } ] }

{ "type": "thing", "name": "control", "body": "console", "w": 1.6, "plate": "中控台",
  "parts": [ { "type": "screen" }, { "type": "screen", "content": "chart", "name": "trend" }, { "type": "panel" } ] }

{ "type": "thing", "name": "samples", "body": "frame", "w": 1.0, "h": 1.8, "plate": "样本架",
  "parts": [ { "kit": "bin", "face": "top", "color": "#2f6fa8" } ] }
```

## Checks

- `build.mjs` stops on an unknown body, part type, face or kit element, on an `at` outside 0–1 and on a part name used twice. Each message lists what is allowed.
- It warns when a plate's words are not in the deck; the deck still builds.
- The engine notes, in verify's engine notes, a part that overlaps another, finds no clear spot, or is bigger than its face.
- Fix these in the description. The camera and the callouts follow the points by themselves.

## Limits

- A thing is a body with parts on its faces. Something with moving or jointed parts (a robot, a forklift), or a person at work, is a kit element: use it, or add it as a `kit` part.
- The kit has no chair, so a `person` part stands; a seated operator is a `desk` item in a space.
- Keep a thing to the parts that identify it. Ten small parts read as clutter at the distance the camera keeps.
