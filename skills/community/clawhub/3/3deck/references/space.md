# Space: a place built from a description

When the talk happens in one place, indoors or outdoors, describe the place in `3deck.json` instead of writing scene code. The engine (`assets/engine/space.js`) builds it. It does the parts that go wrong in hand-written scenes:
- proportions, materials and light
- where every item stands
- the camera for every page, kept inside the room
- the names the deck points at

`build.mjs` checks the description against the catalog (`assets/engine/space.json`) and stops when the deck names something the room does not have.

Use it for meeting rooms, studios, offices, classrooms and labs, factory halls, clinics and wards, machine rooms, and outdoors for garden plots, parks and street fronts: any talk whose things stand along a wall, a fence or a row of shops. For journeys, weather and other worlds (a flooded street in the rain, a route through space), use a ready-made scene (`references/metaphors.md`).

## Example

```json
{
  "scene": "space",
  "text": "world",
  "space": {
    "room": "meeting",
    "light": "night",
    "stations": [
      { "items": [ { "type": "display", "name": "rules" },
                   { "type": "table", "name": "prep", "seats": 10, "people": 4, "props": ["pad", "laptop", "cup"] } ] },
      { "items": [ { "type": "board", "name": "timeline", "w": 2.8, "presenter": true },
                   { "type": "board", "name": "facts", "stand": true } ] },
      { "items": [ { "type": "notes", "name": "wall", "groups": ["whys", "stop", "trigger", "amplify", "gap"] } ] },
      { "items": [ { "type": "board", "name": "actions", "glass": true, "w": 2.6 }, { "type": "shelf", "name": "books" } ] },
      { "items": [ { "type": "kanban", "name": "tasks", "columns": ["todo", "doing", "done"] },
                   { "type": "clock", "name": "weekly" }, { "type": "poster", "name": "record" } ] }
    ]
  }
}
```

This is the whole scene of the retrospective demo (`demo/interior`): a night-time meeting room with five stations. In the deck:
- `data-on="rules"` puts a page on the screen.
- `data-at="prep.pad"` pins a callout to the notepad on the table.
- `data-at="wall.whys"` pins a callout to the "whys" group of sticky notes.

## Fields

| Field | Values |
| --- | --- |
| `room` | Indoors: `meeting` (charcoal walls, walnut slats, dark floor, linear pendants, a thin LED line), `studio` (plaster, oak floor, warm lamps), `office` (pale walls, light oak), `factory` (a hall 5 m high: block walls, a concrete floor with yellow walkway lines, steel roof trusses, high-bay lamps, steel columns between the stations, a roller door at the near end), `clinic` (an emergency department, a ward, a treatment room: pale walls with a teal stripe and a bumper rail, a vinyl floor, a suspended ceiling with light panels, cubicle curtains between the stations, porthole doors at the near end), `machine` (a machine room, a data centre: light grey wall panels, a raised floor of grey tiles, a dark open ceiling with yellow cable trays and a red suppression pipe, cool white light, a steel door with a card reader at the near end). Outdoors: `garden` (lawn, gravel path, timber fence, hedge and trees behind), `park` (lawn, paved path, clipped hedge, a row of trees), `street` (paving, shop fronts and facades, the kerb and the road). A lab or a control room has no room of its own: take `office` (pale and clean) and build the instruments as `thing` items (`references/compose.md`). Default `meeting` |
| `light` | `night`, `dusk`, `day`. Indoors: what the windows show, the room lit by its lamps. Outdoors: the sky and the sun; at night the moon, lit windows and warm lamps near the stations. Default `night` |
| `stations` | Exactly one per zone, in zone order: station 0 is zone 0. Each is `{ "items": [ ... ] }` |
| item `type` | One of the items below |
| item `name` | Lowercase letters, digits, `-` or `_`; no dots. It is the name the deck uses. Unique in the room. An item without a name is scenery |

## Items

Slot says where an item stands:
- **wall**: hangs on the back wall, or outdoors stands against the back edge (fence, hedge, shop front), left to right in the order you list them.
- **side**: stands on the floor or the ground against the wall or the edge and takes its own width.
- **front**: stands in front of the wall or the edge, toward the camera. A front item never stands in front of a carrier with a page on it: it moves to the side (except a table turned head-on to its screen).
- **sky**: above the station, behind the edge (outdoors only); it takes no room on the ground.

Some items belong indoors and some outdoors; `build.mjs` stops on a mismatch and names the item to use instead.

| Item | Slot | Carries a page (`data-on`) | Points (`data-at`) | Options |
| --- | --- | --- | --- | --- |
| `display` | wall | yes (screen) | `name` | `size`: `s`/`m`/`l`; `content`: `dashboard`/`chart`/`doc` (shown when no page is on it) |
| `board` | wall | yes (whiteboard) | `name` | `w` (metres, default 2.4); `glass`: frameless glass board; `stand`: mobile board on wheels (then a side item); `presenter`: a person at its left, pointing |
| `poster` | wall | yes (framed print) | `name` | `w`, `h` |
| `book` | side | yes (open book on a stand; pages `name.L`, `name.R`) | `name` | |
| `notes` | wall | no | `name`, `name.<group>` for each group | `groups`: 1–6 names you choose; `presenter` |
| `kanban` | wall | no | `name`, `name.<column>` | `columns`: 2–5 names you choose |
| `clock` | wall | no | `name` | |
| `window` | wall | no | `name` | `w`; shows what `light` says |
| `shelf` | side | no | `name` | |
| `desk` | side | no | `name`, `.screen`, `.laptop`, `.lamp`, `.person` | `person`: false for an empty chair |
| `lounge` | side | no | `name`, `.sofa`, `.lamp` | |
| `plant` | side | no | `name` | |
| `table` | front | no | `name`, `.people` (if anyone sits), `.<prop>` for each prop | `seats` 4–12 (8); `people` (3); `props`: any of `laptop`, `pad`, `cup`, `phone`, `papers` (default `laptop`, `pad`, `cup`) |
| `person` | front | no | `name` | `pose`: `stand`/`point` (points at the station's first wall item) |
| `floor` | front | yes (words on the floor) | `name` | `w` (metres, default 3.2), `d` (default 0.6 × `w`). Indoors and on paving: a dark inlay edged with a thin line of light; on a lawn the words sit on a slate slab set into the grass, so light letters stay legible. Fits every room |

Those are indoor items, except `poster`, `plant`, `person` and `floor`, which go anywhere. Outdoors:

| Item | Slot | Carries a page (`data-on`) | Points (`data-at`) | Options |
| --- | --- | --- | --- | --- |
| `sign` | wall | yes | `name` | `style`: `notice` (a roofed notice board on two posts, the default), `post` (a small sign on posts), `aframe` (an A-frame chalkboard on the ground); `w` |
| `beds` | front | no | `name`, `name.<bed>` for each bed, `.people` (if anyone stands there) | `beds`: 1–6 names you choose; `crops`: one per bed from `leafy`, `herbs`, `flowers`, `tomatoes`, `beans`, `soil` (bare earth, new seedlings); `people`: 0–2 |
| `shed` | side | no | `name`, `.door` | |
| `tap` | side | no | `name`, `.barrel`, `.can` | a standpipe tap, a rain barrel, a watering can |
| `compost` | side | no | `name` | |
| `tools` | side | no | `name` | spade, fork and rake against the fence |
| `tree` | side | no | `name` | `kind`: `broad`/`round`/`cone` |
| `bench` | front | no | `name`, `.people` | `people`: 0–2 (1) |
| `picnic` | front | no | `name`, `.people`, `.<prop>` | `people`: 0–4 (2); `props`: any of `cup`, `papers`, `pad`, `basket` (default `cup`, `papers`) |
| `lamp` | side | no | `name` | a street lamp, lit at dusk and night |
| `flowers` | front | no | `name` | a flower border |
| `sky` | sky | yes (words in the sky) | `name` | `w` (default 10). Written large across the sky above the station, behind the edge, read from the path looking up; soft light at night and dusk, deep blue ink by day. Takes no room on the ground; tall trees in front of it are left out. `garden` and `park` only |

In a `factory` the indoor items above fit too (a `display` hangs on a steel panel there), and these stand only in a `factory`:

| Item | Slot | Carries a page (`data-on`) | Points (`data-at`) | Options |
| --- | --- | --- | --- | --- |
| `line` | front | no | `name`, `name.<step>` for each step | `steps`: 1–4 names you choose, one work cell each along a conveyor; `by`: who works each step, in order, from `robot` (an arm), `person` (a worker), `machine` (a hood over the belt); default robot, person, machine in turn |
| `machine` | side | no | `name`, `.panel`, `.light` | `status`: `run` (green, the default), `wait` (amber), `stop` (red): the stack light on top |
| `rack` | side | no | `name`, `.cart` (with `cart`) | `bays` 1–3 (2), `levels` 2–3 (3); `cart`: a picking trolley of bins in front |
| `pallets` | front | no | `name`, `.forklift` (unless `forklift: false`) | `count` 1–4 (3) wrapped pallets in a taped lane; `forklift` (true) |
| `dock` | wall | no | `name`, `.truck`, `.door` | a loading door with a truck backed up to it, its doors open and cartons inside |
| `inspect` | front | no | `name`, `.piece`, `.ok`, `.ng`, `.person` (unless `person: false`) | an inspection bench: the part being checked (`.piece`), a green bin for good parts (`.ok`), a red one for rejects (`.ng`), an inspector at its end |

A factory deck carries the factory parts (about 37 KB); a deck in any other room carries none of them.

In a `clinic` the indoor items above fit too, and these stand only in a `clinic`:

| Item | Slot | Carries a page (`data-on`) | Points (`data-at`) | Options |
| --- | --- | --- | --- | --- |
| `bed` | front | no | `name`, `.rail`, `.iv` | a hospital bed, head to the wall: rails, pillow, blanket, an IV pole with its bag and line |
| `monitor` | side | no | `name`, `.screen` | a patient monitor on a rolling stand, ECG and pleth traces |
| `crashcart` | side | no | `name`, `.drawers`, `.defib`, `.oxygen` | the red resuscitation trolley: drawers, a defibrillator on top, an oxygen cylinder |
| `vent` | side | no | `name`, `.screen`, `.hose` | a ventilator on its stand, its screen and breathing hose |
| `counter` | front | no | `name`, `.monitor`, `.person` | a triage or reception counter, a nurse and a vital-signs monitor; `monitor`, `person`: false leaves them out |
| `seats` | front | no | `name` | linked waiting seats; `count` 2–6 (4) |
| `sink` | side | no | `name`, `.soap` | a hand-wash basin with its soap dispenser |

In a `machine` room the indoor items above fit too, and these stand only there:

| Item | Slot | Carries a page (`data-on`) | Points (`data-at`) | Options |
| --- | --- | --- | --- | --- |
| `servers` | side | no | `name`, `.label`; front: `.panel`, `.lights`; back: `.cables`, `.fans`, `.power` | a row of server racks; `face`: `front` (servers and their status lights, a storage shelf with a status display; the default) or `back` (patch cords, tied cable bundles, fan grilles, red and black power strips); `count` 2–5 racks (3); `alert`: false turns the status display green (default amber) |
| `pdu` | side | no | `name`, `.meter`, `.breakers`, `.lights` | a power distribution cabinet: meters behind glass, indicator lamps, rows of breakers |
| `ups` | side | no | `name`, `.screen`, `.battery` | a UPS with its status screen, and its battery cabinet |
| `crac` | side | no | `name`, `.screen`, `.return`, `.supply`, `.leak` | a precision air conditioner: the return grille on top, the supply grille low down, a leak-detection cable on the floor |

A clinic or machine-room deck carries its room's parts (about 18 KB); a deck in any other room carries none of them.

For a thing none of these is (an analyser, a centrifuge, a scanner, a kiosk, a tank), any room takes a `thing`: a body and the parts that say what it is, put together by the engine (`compose.md`):

| Item | Slot | Carries a page (`data-on`) | Points (`data-at`) | Options |
| --- | --- | --- | --- | --- |
| `thing` | side (`"slot": "front"`: in the room) | no | `name`, `name.<part>` for each named part (or the only part of its type), `.plate` | `body`, `w`, `h`, `d`, `color`, `parts` (required), `plate`: see `compose.md` |

`node scripts/build.mjs 3deck.json --names` lists every name the room offers, station by station.

## From the content to the place

Do this in wizard step 2 when the user names no scene. Use the user's language for labels, but keep names in lowercase English.

1. **Where does this talk happen?** Name the real place where its subject is handled:
   - a retrospective or a planning session: a meeting room
   - a design review: a studio
   - a team practice or onboarding: an office
   - a community garden, allotments, school gardening: a garden
   - a walk, a neighbourhood plan, outdoor events: a park
   - a shop, a local campaign, a market: a street
   - a production line, a plant tour, manufacturing, warehousing, shipping: a factory
   - an emergency department, a ward, triage, patient care: a clinic
   - a data centre, a server room, IT operations, power and cooling: a machine room
   
   Pick `room` and `light` from that: `night` for a calm, focused mood, `day` for an open, bright one.
2. **For each zone, what do its pages talk about?** For every page, write down the one thing it is about.
3. **Give each thing the item that would really hold it.**
   - A page of words that someone would put up for the group goes on a carrier:
     - rules, an agenda or a summary: a `display` (outdoors: a `sign`)
     - a page worked out together (a timeline, a comparison): a `board` (outdoors: a `sign` with `"style": "aframe"`)
     - a lasting statement or principles: a `poster` (outdoors: a `sign`)
     - a quote or a record: a `book`
     - the way to go, the steps to follow on this spot, "you are here", a rule for the place: a `floor` (words printed on the floor or the ground, read at an angle; a title and a few short lines)
     - outdoors, a vision, a promise, one big statement: a `sky`
   - Several points about one thing go on the parts of one item:
     - the people, their laptops and notes: a `table`
     - ideas or causes that belong in groups: `notes`, with a group per point
     - work in stages: a `kanban`, with a column per stage
     - a routine or a deadline: a `clock`
     - outdoors, things to plant or plots to share: `beds`, with a bed per point and a crop that matches it
     - outdoors, a meeting or a plan made together: a `picnic` table with `papers`
     - in a factory, the steps of a process: a `line`, with a step per point and who works it (`by`)
     - in a factory, a machine and its state: a `machine`; stock and picking: a `rack` (`cart` for the trolley); goods ready to go: `pallets` (`.forklift`); loading and shipping: a `dock` (`.truck`); checking and rejects: an `inspect` bench (`.piece`, `.ok`, `.ng`)
     - in a clinic, a patient and their care: a `bed` (`.rail`, `.iv`) with a `monitor`; an emergency: a `crashcart`, a `vent`; arrival and triage: a `counter` (`.person`, `.monitor`) and `seats`; hygiene: a `sink`
     - in a machine room, servers and their state: `servers` (`.panel`, `.lights`; turned round, `face: back`, for cabling, fans and power: `.cables`, `.fans`, `.power`); power: a `pdu` (`.meter`, `.breakers`) and a `ups` (`.screen`, `.battery`); cooling: a `crac` (`.return`, `.supply`, `.leak`)
     - a piece of equipment or an object that none of these is (an analyser and its inlet, a kiosk and its ticket slot, a tank and its gauge): a `thing`, its parts named after the points (`compose.md`)
   - A thing that is in the room but not on a page (a shelf, a plant) is scenery. At most one per station.
4. **Keep each station small:** one main item, and one or two beside it. A station with five items is too wide for the camera to show well. Two pages of words in one zone means two carriers at that station, and at most one more thing beside them.
5. **Vary the carriers.** Pages that all sit on the same kind of carrier look like one slide repeated, however good each is. Mix kinds across the talk: indoors a whiteboard, a display, a mobile board (`"stand": true`), a glass board, a poster, words on the floor; outdoors a notice board, an A-frame (`"style": "aframe"`), a post sign, words on the ground, words in the sky. The cover, the end and a page with nothing to sit on can lean back (`data-lean`, `references/deck-format.md`). A page about things you can see (a plot, a tap, a bed of herbs) is better as callouts on those things than as a list on a board. `build.mjs` notes three in a row of the same kind.
6. **Name items after what they hold in the talk** (`rules`, `timeline`, `causes`), not after their type. Then the deck reads clearly: `data-on="timeline"`.
7. **Mark the deck:**
   - `data-on="<carrier>"` on the wrapper of a page of words
   - `data-at="<name>"` or `"<name>.<part>"` on each callout (`references/deck-format.md`)
   
   Write `space` into `3deck.json` first; then `build.mjs 3deck.json --names` lists every name it offers. Then build. A name the room lacks stops the build with the closest names it has.

Show the user the result as a table (station, items, what each page sits on) before building. Then show screenshots.

## What the engine does for you

- **Layout.** Stations stand along the back wall of one long room, in zone order, with plants and slat panels between them. The near end is a window wall and the far end a glass partition onto a corridor.
- **Tables.** A table at a station that also has a screen or board turns its head to that wall, the way meeting rooms are laid out. People sit along its sides and nobody blocks the screen. On its own, a table runs along the wall.
- **Camera.**
  - A page on a carrier is shot in its surroundings, from a side where nothing stands in front, nothing is close to the lens, and no other carrier is cut in half by the frame edge. One of the station's own things (what the page is about; not another page's carrier, not what dresses the room: a plant, a lamp, a shelf, a clock, a window) stands in the picture beside the words: the camera turns up to 24 degrees, puts the words to one side and stands back while the text stays readable. So give each carrier its thing in the same station (the whiteboard beside the conveyor, the screen beside the counter); `verify carrier` fails a page whose station shows nothing beside its words, unless every thing there has callouts of its own on another page (it is shown close up there). A long page keeps the camera close: give such a page a station of its own, or fewer words.
  - Words on the floor are shot square on from their foot, looking down at about 50 degrees, with the station beyond them in the upper part of the frame. The tallest thing standing behind the words (an instrument, a machine; not a plant or what hangs on the wall) stays whole in the frame up to 1.6 m: the camera tips up and, if the words would leave the bottom, stands back a little. Words in the sky are shot from eye height on the path, looking up, with the treetops along the bottom of the frame.
  - A page of callouts is framed on its points, nearly face on for the wall and three-quarter from above for a table.
  - Any other page shows its station, with the subject right of centre.
  - The cover looks into the room past the first station; the end looks back from the last.
  - Every move stays inside the room.
- **Width.** A carrier is sized for a page of about six lines; the engine scales the page to fit its face. Make it wider (`"w"`) only when verify `read` or the engine's warning says the text comes out under 14 px.
- **Carriers without a page** show their own content: a dashboard on the display, a marker drawing on the board, a print in the frame.
- **Light.** One shadowed light follows the camera, lights gather at the nearest stations (warm; cool white in a machine room), and LED lines run along the ceiling and the wall.

## Limits

- One place, one back wall or edge. A talk that moves between places (outside to inside, street to office) needs a ready-made scene or a new one.
- No custom furniture beyond a `thing`. A piece of equipment that is missing is a `thing` (`compose.md`); anything it cannot describe (a place that moves, a crowd, a vehicle on the move) needs a scene (`scene-contract.md`), where the kit elements can be placed by hand, the factory ones included (`conveyor`, `machine`, `robot`, `rack`, `pallet`, `forklift`, `truck`, `workbench`, `bin`, `cart`).
- `office` has pale walls in any light, and `day` brightens every room and every outdoor place. Pages on carriers are fine there (the ink follows the carrier), and the engine lays a graded band under the cover's and the end's words and a glass plate (in the callouts' manner) under a callout page's bare title, as deep as the picture behind them needs (verify `contrast` measures it). A content page that floats with bare white text needs a glass panel behind it (`look.md`). Pick the place by the content first; the light can follow the mood.
- A failing check on a space (`path`, `depth`, `carrier`) points at the engine, not at your description: the engine places everything and moves the camera. Keep the items that fit the content; do not swap a board for a screen to quiet a check. Report the check and the slide to the user.
- A `presenter` stands at the left of the board. On a page with many words the camera comes close and may cut the person off: give presenters to boards whose pages are short.
