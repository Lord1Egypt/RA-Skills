---
name: plandl
description: Design, check and draw floor plans with PlanDL, a grid language for house layouts. Use when asked to plan, sketch, lay out, draw or revise a floor plan, house plan, apartment or room layout, or to place rooms, doors, windows or furniture; also when editing .plandl files, rendering them to PNG or SVG, or sharing a plan as a plandl.com editor link.
---

# PlanDL floor plans

PlanDL describes a floor plan as text: a rectangular grid, rooms as ranges of grid cells, doors that connect rooms
by name, and windows and furniture placed along room walls. The `plandl` CLI checks a plan as a home (reachable
rooms, door swings, windows, fixtures, clearances) and renders it to PNG so you can look at it.

Run it with `npx -y plandl <command>` (Node.js 18+, nothing to install). Before writing a plan, read both parts
of the specification once:

- `npx -y plandl spec`, the language: every line a plan can hold, each parameter and what it means. Read it to write
  the plan.
- `npx -y plandl guide`, what `check` expects of a plan: each room type's rules, the standard furniture sizes, the
  clearances and every warning, with the commands. Read it so the plan meets them on the first try, and to look up a
  warning check gives.

`npx -y plandl spec --all` prints both, the language first. The same reference is online at
[plandl.org/docs/language](https://plandl.org/docs/language/), and [plandl.org/docs/ai-agents](https://plandl.org/docs/ai-agents/)
explains how agents use PlanDL.

If the PlanDL MCP server (`https://plandl.com/mcp`, which the Claude Code plugin installs) is connected, its tools
do the same work without the CLI. The workflow below does not change:

- `get_plandl_spec` gives the specification.
- `check_plan` checks a plan, and `infer_plan` and `orient_plan` work like `infer` and `orient`.
- `render_svg` draws the 2D plan as SVG or PNG. `render_3d` draws the 3D model, from above, from outside or from
  inside a room, optionally lit by the sun.
- `save_plan` stores a plan and returns its editor link, like `publish`.
- `load_plan` reads a saved plan from its id or link.

The render tools also save the plan, publicly, to return a view link. Pass `link: false` unless the user wants a
link.

## Workflow

1. List the rooms the brief needs, each with a TYPE and a target size.
2. Write `<name>.plandl`, starting with `VERSION 1.0`. Put grid lines wherever a wall starts or stops.
3. `npx -y plandl check <name>.plandl` and fix what it reports. Every message gives the line, a code and the
   numbers needed to fix it; fix errors first, then warnings, then run check again. Repeat until it prints
   `valid` with no warnings. Exit code 0 means valid; 1 means errors (with `--strict`, warnings too).
4. `npx -y plandl png <name>.plandl` writes `<name>.png`. Open the image and look at it: room proportions,
   where doors and furniture landed, labels that collide. Add `--clearances` to see the free floor each item
   needs (the areas warnings talk about) and `--grid` to see the grid-line indices that X=[..] and Y=[..] use.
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
npx -y plandl spec                       # the language: every line, parameter and what it means
npx -y plandl guide                      # what check expects: room-type rules, furniture sizes, clearances, warnings
npx -y plandl check plan.plandl          # errors, warnings, room table (areas, access, windows)
npx -y plandl check plan.plandl --json   # the same as data
npx -y plandl png plan.plandl [-o out.png] [--width 1600] [--clearances] [--grid] [--storey Name] [--units us]
npx -y plandl compile plan.plandl -o plan.svg   # SVG, same drawing options as png
npx -y plandl infer plan.plandl --write  # write computed sizes, areas and access into the source
npx -y plandl publish plan.plandl        # store on plandl.com, print the editor link (see below)
npx -y plandl hash house.plandl          # a plan's hash, for PLAN HASH=... in a site plan
```

## Sharing a plan

`npx -y plandl publish plan.plandl` stores the plan on plandl.com, the PlanDL editor, and prints an `Editor:` link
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
`DOWN`, `GABLES=[Room_SIDE,...]`); without one it is hipped at 35°. See `npx -y plandl spec` for storeys, stairs, MERGE (L-shaped rooms), carports (`TERRACE TYPE=CARPORT`
with a `CAR`), garages (`ROOM TYPE=GARAGE` with `DOOR ... TYPE=SECTIONAL|ROLLER|TILT`), saunas (`ROOM TYPE=SAUNA`
with a `BENCH` and a `HEATER`, its door opening outward), pools (`POOL` on a terrace), gardens (a fenced `PLOT` with
`GATE` and `WALKWAY`, `FENCE=OPEN` or `FENCE_BOTTOM=OPEN` for a see-through fence; `TREE`, `BUSH`, `FLOWERS` placed
from its fence, `WALL=Garden_TOP`; `BARBECUE` on a terrace or the plot), round and oval tables
(`TABLE SHAPE=ROUND|OVAL`), floor-length windows (`WINDOW ... TALL=TRUE`, nothing may stand in front), curtains (`WINDOW ... CURTAINS=TRUE`, which
keep the floor under them clear), counter stools at
a kitchen island (`ISLAND ... STOOLS=FRONT|BACK [SEATS=n]`), coat `HOOKS` over a `SHOE_BENCH` in the hall, kitchen
wall units (`WALL_CABINET`) and a cooker `HOOD` over the `OVEN`, written on the same wall as the base units under them
(they take no floor, but never hang over a window), and every furniture type. Enter a stair at its foot and leave it at its head: an opening in the side of a flight counts only
beside its first or last step (`STAIR_WRONG_END`).
