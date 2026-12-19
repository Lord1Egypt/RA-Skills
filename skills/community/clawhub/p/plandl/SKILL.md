---
name: plandl
description: Design, check and draw floor plans with PlanDL, a grid language for house layouts. Use when asked to plan, sketch, lay out, draw or revise a floor plan, house plan, apartment or room layout, or to place rooms, doors, windows or furniture; also when editing .plandl files, rendering them to PNG or SVG, sharing a plan as a plandl.com editor link, or turning a picture of a floor plan into an editable one.
---

# PlanDL floor plans

PlanDL describes a floor plan as text: a rectangular grid, rooms as ranges of grid cells, doors that connect rooms
by name, and windows and furniture placed along room walls. The `plandl` CLI checks a plan as a home (reachable
rooms, door swings, windows, fixtures, clearances) and renders it to PNG so you can look at it.

Run it with `npx -y plandl@0.9.2 <command>` (Node.js 18+, nothing to install). Read the specification a part at a time:

- `npx -y plandl@0.9.2 spec` prints the core, about 15 KB. Read all of it before writing a plan. It has the syntax, every
  line of an ordinary home with its parameters, the essentials of grid, walls, doors, windows, furniture and room types,
  an example and the workflow. It ends with an index of sections, each with its size. Those marked add-on (roofs,
  carports, garages, cars and pools, gardens, sites) have lines the core does not list: load one when the brief asks
  for it.
- `npx -y plandl@0.9.2 spec <section>` prints one section, such as `storeys-stairs`, `furniture`, `clearances`, `roofs` or
  `gardens`. Load a section when the plan needs that topic, or to look up a warning: `checks` lists every
  warning code but the add-ons' own, which are in their sections.
  A topic's section gives the language's lines first, then the guide's rules and checks for them.
- `npx -y plandl@0.9.2 spec --main` prints the main specification whole, about 72 KB, and `--all` the add-ons too, about 97 KB.
  Don't load either whole into a prompt.

The same text is online. [plandl.org/spec/core.txt](https://plandl.org/spec/core.txt) is the core and
`plandl.org/spec/<section>.txt` is each section; spec.txt and guide.txt there are the main specification,
addons.txt the add-ons.
[plandl.org/docs/ai-agents](https://plandl.org/docs/ai-agents/) explains how agents use PlanDL.

If the PlanDL MCP server is connected, its tools do the same work without the CLI. It is `https://plandl.com/mcp`,
which the Claude Code plugin installs. The workflow below does not change:

- `get_plandl_spec` gives the core and its index. Call it again with `section` for each section you need.
- `check_plan` checks a plan, and `infer_plan` and `orient_plan` work like `infer` and `orient`.
- `render_svg` draws the 2D plan as SVG or PNG, for you to look at.
- `open_plan` opens the plan for the user in the PlanDL app, inside the chat in hosts with MCP Apps (Claude, ChatGPT,
  VS Code and others). View shows the 2D drawing or the 3D model with the sun, storeys and a walk through it; Edit lets
  the user move grid lines, rooms, doors, windows and furniture. When the user presses Send, the edited plan is saved
  and comes back to you as a message with its new id and a diff of its text. Hosts without apps show nothing; use
  `render_svg` there.
- `save_plan` stores a plan and returns its editor link, like `publish`.
- `load_plan` reads a saved plan from its id or link.
- `import_picture` reads a picture of an existing floor plan (PNG, JPEG, WebP or GIF, one plan to a picture) into PlanDL.
  It returns an `import_id`: call `get_import` with it, about every 10 seconds, until it returns the plan's text, usually
  within one to two minutes. Furniture is only approximate, so compare the plan with the picture, then check it and fix
  what is wrong. It is free, with a daily limit shared by everyone. The picture goes through OpenRouter to an AI model at OpenAI,
  and plandl.com keeps it privately for 30 days: import one only when the user wants that, and leave out pictures with
  personal details.

`render_svg` and `open_plan` also save the plan, publicly, to return a view link. Pass `link: false` unless the
user wants a link.

`import_picture` takes a public `https` link to the picture file as `image_url`. For a file on disk (about 4 MB at most),
send the call from the shell, since base64 can't be written out by hand, then use `get_import` with the `import_id` it
prints:

```sh
node -e 'console.log(JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "import_picture",
  arguments: { image_data: require("fs").readFileSync(process.argv[1], "base64") } } }))' plan.png |
  curl -s https://plandl.com/mcp -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -d @-
```

## Workflow

1. List the rooms the brief needs, each with a TYPE and a target size.
2. Write `<name>.plandl`, starting with `VERSION 1.0`. Put grid lines wherever a wall starts or stops.
3. `npx -y plandl@0.9.2 check <name>.plandl` and fix what it reports. Every message gives the line, a code and the
   numbers needed to fix it; fix errors first, then warnings, then run check again. Repeat until it prints
   `valid` with no warnings. Exit code 0 means valid; 1 means errors (with `--strict`, warnings too).
   If you can look at images and check prints warnings, run `npx -y plandl@0.9.2 png <name>.plandl --issues` and open
   `<name>.png` before you move anything: each warning is marked in red where it is, with a number, and the command
   prints the warnings with the same numbers. A filled area is where things clash; a dashed outline is the thing the
   warning is about. A plan with errors is not drawn, so fix errors first.
4. `npx -y plandl@0.9.2 png <name>.plandl` writes `<name>.png`. Open the image and look at it: room proportions,
   where doors and furniture landed, labels that collide. Add `--clearances` to see the free floor each item
   needs (the areas warnings talk about) `--grid-labels numbers` to see the grid-line indices that X=[..] and Y=[..] use, and `--grid` for the grid
   with the distances between its lines.
5. Change the plan and go back to step 3 until the plan both checks clean and looks right.

## Example

```text
VERSION 1.0
# A one-bedroom house. Grid lines at x = 0, 3.5, 5, 9 m and y = 0, 3, 7 m.
GRID LINES_X=[3.5m,+1.5m,+4m] LINES_Y=[3m,7m]
ROOM NAME=Hall TYPE=CIRCULATION X=[1,2] Y=[0,2]
ROOM NAME=Bathroom TYPE=BATHROOM X=[0,1] Y=[0,1]
ROOM NAME=Bedroom TYPE=BEDROOM X=[0,1] Y=[1,2]
ROOM NAME=Living LABEL="Living room" TYPE=LIVING X=[2,3] Y=[0,1]
ROOM NAME=Kitchen TYPE=KITCHEN X=[2,3] Y=[1,2]
DOOR BETWEEN=[OUTSIDE,Hall] SIDE=BOTTOM WIDTH=900mm
DOOR BETWEEN=[Hall,Bathroom] WIDTH=800mm
DOOR BETWEEN=[Hall,Bedroom] WIDTH=800mm
OPENING BETWEEN=[Hall,Living] WIDTH=1200mm
OPENING BETWEEN=[Living,Kitchen] WIDTH=1500mm AT=END
WINDOW WALL=Bedroom_LEFT OFFSET=1200mm WIDTH=1500mm
WINDOW WALL=Living_BOTTOM OFFSET=1200mm WIDTH=1800mm
WINDOW WALL=Kitchen_RIGHT OFFSET=1500mm WIDTH=1200mm
BED WALL=Bedroom_TOP OFFSET=900mm PADDING=50mm WIDTH=1600mm NIGHTSTANDS=BOTH
SHOWER WALL=Bathroom_LEFT OFFSET=1800mm WIDTH=900mm
TOILET WALL=Bathroom_TOP OFFSET=1600mm WIDTH=400mm
SINK WALL=Bathroom_BOTTOM OFFSET=200mm WIDTH=600mm
SOFA WALL=Living_TOP OFFSET=200mm PADDING=100mm WIDTH=2000mm
OVEN WALL=Kitchen_TOP OFFSET=100mm WIDTH=600mm
SINK WALL=Kitchen_TOP OFFSET=700mm WIDTH=800mm
FRIDGE WALL=Kitchen_TOP OFFSET=1500mm WIDTH=700mm
TABLE WALL=Kitchen_LEFT OFFSET=600mm WIDTH=1400mm DEPTH=800mm CHAIRS=[FRONT]
```

X and Y are grid-line indices (X runs right, Y runs up the drawing). `WALL=Room_SIDE OFFSET=` places an item
along that wall's inner face, measured from its lowest X or Y end (the inside corner). `DOOR BETWEEN=[A,B]` lets the compiler place the door on
the wall the two spaces share; `OUTSIDE` is outside the building.

## Commands

```sh
npx -y plandl@0.9.2 spec                       # the core: syntax, every line, essentials, workflow, index of sections
npx -y plandl@0.9.2 spec furniture             # one section (spec storeys-stairs, spec clearances, spec checks, ...)
npx -y plandl@0.9.2 check plan.plandl          # errors, warnings, room table (areas, access, windows)
npx -y plandl@0.9.2 check plan.plandl --json   # the same as data
npx -y plandl@0.9.2 png plan.plandl [-o out.png] [--width 1600] [--issues] [--clearances] [--grid | --grid-labels numbers] [--storey Name] [--units us]
npx -y plandl@0.9.2 compile plan.plandl -o plan.svg   # SVG, same drawing options as png
npx -y plandl@0.9.2 infer plan.plandl --write  # write computed sizes, areas and access into the source
npx -y plandl@0.9.2 publish plan.plandl        # store on plandl.com, print the editor link (see below)
npx -y plandl@0.9.2 hash house.plandl          # a plan's hash, for PLAN HASH=... in a site plan
```

## Sharing a plan

`npx -y plandl@0.9.2 publish plan.plandl` stores the plan on plandl.com, the PlanDL editor, and prints an `Editor:` link
(`https://plandl.com/edit#<id>`) and a `Plan text:` link. Publishing makes the plan **publicly readable** by anyone
with the link, and it cannot be taken down from the CLI. Publish only when the user asks for a link or to share
the plan, never as a routine step; then give the user the editor link. The id comes from the plan's text, so
publishing the same text again gives the same link, and every edit gives a new one.

`publish` runs check first and refuses a plan with errors (warnings are fine). If plandl.com refuses the plan
(HTTP 422, usually because it reads an older PlanDL than the CLI), tell the user its message; it exits 1.

A site places other plans, such as several houses on a plot: `PLAN NAME=HouseA HASH=<plandl hash of its file> X=1 Y=1
ROTATE=90 [MIRROR=TRUE]` puts the house's outer bottom-left corner on that grid intersection, turned clockwise.
Keep the houses in the site's folder (or below it); `check` finds them by hash and reports their own warnings on the
`PLAN` line. Editing a house changes its hash, so run `plandl hash` again and update `HASH`.

Multi-storey houses use `STOREY` lines and `STAIR`; `png` draws the storeys side by side, or one with
`--storey`. A `ROOF` line under a storey sets its roof in 3D (`TYPE=HIP|GABLE|SHED|FLAT`, `PITCH`, `OVERHANG`,
`DOWN`, `GABLES=[Room_SIDE,...]`); without one it is hipped at 35°. `ROOF OVER=Terrace` roofs a terrace on posts
(a veranda: a lean-to falling away from the house unless `TYPE=FLAT|HIP|GABLE`); keep doors and furniture clear of its posts. A `COLUMN X=1 Y=2 [WIDTH=250mm] [SHAPE=ROUND]` stands where two grid lines cross, at least one of them in `BEARING`,
and is as solid as a wall. The sections (`npx -y plandl@0.9.2 spec <section>`) cover storeys and stairs, MERGE (L-shaped rooms), carports (`TERRACE TYPE=CARPORT`
with a `CAR`), garages (`ROOM TYPE=GARAGE` with `DOOR ... TYPE=SECTIONAL|ROLLER|TILT`), saunas (`ROOM TYPE=SAUNA`
with a `BENCH`, in two tiers there, 1050mm deep (`TIERS=1|2|3`), and a `HEATER`, its door opening outward), pools (`POOL` on a terrace), gardens (a fenced `PLOT` with
`GATE` and `WALKWAY`, `FENCE=OPEN` or `FENCE_BOTTOM=OPEN` for a see-through fence; `TREE`, `BUSH`, `FLOWERS` placed
from its fence, `WALL=Garden_TOP`, trees `TYPE=CONIFER|BIRCH|FRUIT|PALM`, bushes `TYPE=EVERGREEN|FLOWERING`; `BARBECUE` on a terrace or the plot), round and oval tables
(`TABLE SHAPE=ROUND|OVAL`), floor-length windows (`WINDOW ... TALL=TRUE`, or `TALL=CEILING` up to the ceiling; nothing may stand in front), glass doors (`DOOR ... GLASS=TRUE`, which count as a window in an outer wall; a window never opens, so French windows are `DOOR ... LEAVES=2 GLASS=TRUE`), a door set into a window (a `DOOR` whose `OFFSET` and `WIDTH` lie inside a `WINDOW` on the same wall: a glass entrance, a balcony door), double doors (`DOOR ... LEAVES=2`), sliding and pocket doors (`DOOR ... TYPE=SLIDING|POCKET SLIDE=START|END`, no swing, but free wall as wide as the door on that side, and a pocket only in an inner wall that is not bearing), curtains (`WINDOW ... CURTAINS=TRUE`, which
keep the floor under them clear), counter stools at
a kitchen island (`ISLAND ... STOOLS=FRONT|BACK [SEATS=n]`), coat `HOOKS` over a `SHOE_BENCH` in the hall, kitchen
wall units (`WALL_CABINET`) and a cooker `HOOD` over the `OVEN` or `COOKTOP` (a hob; a `SINK` or `COOKTOP` written inside a `CABINET` or `ISLAND` on the same wall is set into its worktop), written on the same wall as the base units under them
(they take no floor, but never hang over a window), a `MIRROR` over a basin or `MIRROR ... TALL=TRUE` full length
(never over a window or a doorway on its wall), a corner bath (`BATHTUB ... QUADRANT=START|END` curved, `PENTAGON=` straight across, the named end in the room's corner), a squat toilet (`TOILET ... TYPE=SQUAT`, 800mm clear beside and
500mm in front), a `BIDET` beside the toilet (`TYPE=WALL_HUNG` hangs it on the wall, and `BOXED=TRUE` on a box in line with a wall-hung toilet's; 360mm wide, at least 220mm from its neighbours and the side wall), and every furniture type. Enter a stair at its foot and leave it at its head: an opening in the side of a flight counts only
beside its first or last step (`STAIR_WRONG_END`).
