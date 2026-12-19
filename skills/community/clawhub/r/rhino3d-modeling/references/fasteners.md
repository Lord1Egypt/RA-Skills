# Fasteners for 3D Printed Parts

Sizes for joining a printed part to another part with common hardware:
machine screws, nuts, heat-set inserts and thread-forming screws. Metric
first, then inch. All sizes in millimeters unless a table says inches.

`scripts/fit-calc.mjs` prints every number of this file for one screw size,
with the Rhino steps that cut them. From this skill's folder:
`node scripts/fit-calc.mjs screw M3`.

## Contents

1. Choose the joint
2. Clearance holes (the part the screw passes through)
3. Threads in plastic: thread-forming screws and tapped holes
4. Heat-set inserts
5. Nut traps (captive hex nuts)
6. Counterbores and countersinks
7. Screw length and engagement
8. Inch sizes
9. Modeling the features in Rhino
10. Sources

## 1. Choose the joint

| Joint | Use when | The printed part gets |
| --- | --- | --- |
| Screw through, nut behind | Two parts clamp together; both sides reachable | Clearance holes; a nut trap or a washer face |
| Heat-set insert | Opened and closed often; clean metal thread | A pilot hole sized to the insert, in a boss with a thick wall |
| Thread-forming screw | Assembled a few times; cheapest | A pilot hole the screw forms its thread in |
| Captive nut | Thread needed where an insert iron cannot reach | A hex pocket, from the side or below |
| Tapped hole | Fine threads, large parts, resin | A tap drill hole, then a tap |
| Printed thread | Large threads only (M10 and up, lids, knobs) | The thread modeled, with 0.2 to 0.3 mm clearance per side |

The part a screw passes through always gets a clearance hole. Only the part
that holds the thread gets a pilot hole, an insert or a nut.

## 2. Clearance holes

ISO 273 gives three series. For a printed hole, start with **medium**: a
printed vertical hole comes out a little small, so the medium hole prints
close to a fine fit. Use coarse for a hole through two printed parts that
must line up, or for a horizontal hole.

| Thread | Fine (close) | Medium (normal) | Coarse (loose) |
| --- | --- | --- | --- |
| M2 | 2.2 | 2.4 | 2.6 |
| M2.5 | 2.7 | 2.9 | 3.1 |
| M3 | 3.2 | 3.4 | 3.6 |
| M4 | 4.3 | 4.5 | 4.8 |
| M5 | 5.3 | 5.5 | 5.8 |
| M6 | 6.4 | 6.6 | 7.0 |
| M8 | 8.4 | 9.0 | 10.0 |

## 3. Threads in plastic

### Tap drill (for a tap, or as the floor for a thread-forming screw)

| Thread | Pitch | Tap drill |
| --- | --- | --- |
| M2 | 0.4 | 1.6 |
| M2.5 | 0.45 | 2.05 |
| M3 | 0.5 | 2.5 |
| M4 | 0.7 | 3.3 |
| M5 | 0.8 | 4.2 |
| M6 | 1.0 | 5.0 |
| M8 | 1.25 | 6.8 |

### Pilot hole for a thread-forming screw in FDM

Plastic flows around the screw, so the pilot is a little larger than a tap
drill, and a printed hole prints small, so add a little more. Start from the
screw maker's chart when there is one. Otherwise:

| Screw | Pilot hole, FDM start | Note |
| --- | --- | --- |
| M2 | 1.7 to 1.8 | |
| M2.5 | 2.2 to 2.3 | |
| M3 | 2.6 to 2.8 | Prusa's printed parts use about 2.8 for M3 |
| M4 | 3.5 to 3.7 | |
| M5 | 4.4 to 4.6 | |

Engagement length: at least 4 mm for M2, 5 mm for M2.5 to M4. A screw driven
too hard strips printed plastic; set a low torque on a power driver.

## 4. Heat-set inserts

An insert is pressed in with a soldering iron; the plastic melts into its
knurls. The hole size belongs to the insert, not to the thread: two M3
inserts can need different holes. Always use the drawing of the insert you
will buy. The table is for the CNC Kitchen standard inserts, sold by Prusa
and others:

| Insert | Length | Outer diameter | Hole diameter | Smallest boss diameter (outer + 2 x 1.6) | Blind hole depth (length + 1) |
| --- | --- | --- | --- | --- | --- |
| M2 x 3 | 3.0 | 3.6 | 3.2 | 6.8 | 4.0 |
| M3 x 5.7 | 5.7 | 4.6 | 4.0 | 7.8 | 6.7 |
| M4 x 8.1 | 8.1 | 6.3 | 5.7 | 9.5 | 9.1 |
| M5 x 9.5 | 9.5 | 7.1 | 6.5 | 10.3 | 10.5 |

- **The hole in the model.** A 4.0 mm hole modeled in CAD may print at 3.8.
  In a published test, a 4.2 mm CAD hole gave an easy install for an insert
  that asks for 4.0. Model the maker's number plus 0.1 to 0.2 mm for a
  vertical printed hole, or test.
- **The wall.** Keep at least 1.6 mm of plastic around the hole, measured as
  the insert's drawing measures it, and use three or more perimeters in the
  slicer. The boss column above is the insert's outer diameter + 2 * 1.6,
  because the insert pushes the plastic out to its own diameter.
- **The depth.** A blind hole is the insert length plus about 1 mm, more if
  the screw tip goes past the insert.
- **Room for the iron.** Leave space above the hole for the tip to come in
  straight.
- Heat-set inserts need a thermoplastic: PLA, PETG, ABS, ASA, nylon. Cured
  resin does not melt; use a press-fit or glued insert there.

Other insert makers give other holes, for example M3 4.0, M4 5.6, M5 6.4 and
M6 8.0 mm for one supplier's standard brass inserts.

## 5. Nut traps

A hex pocket that holds a nut so it cannot turn. Nut sizes (across flats x
height); the larger of the ISO 4032 and DIN 934 heights is given:

| Thread | Nut across flats | Nut height | Pocket across flats | Pocket depth |
| --- | --- | --- | --- | --- |
| M2 | 4.0 | 1.6 | 4.2 | 1.8 |
| M2.5 | 5.0 | 2.0 | 5.2 | 2.2 |
| M3 | 5.5 | 2.4 | 5.7 | 2.6 |
| M4 | 7.0 | 3.2 | 7.2 | 3.4 |
| M5 | 8.0 | 4.7 | 8.2 | 4.9 |
| M6 | 10.0 | 5.2 | 10.2 | 5.4 |
| M8 | 13.0 | 6.8 | 13.2 | 7.0 |

- Pocket across flats = nut + 0.1 to 0.4 mm (0.2 is a normal fit); pocket
  depth = nut height + 0.2 to 0.3 mm. A nyloc nut is taller (M3 about 4.0, M4
  about 5.0).
- **A hexagon by its radius.** Rhino's `Polygon` (`NumSides=6`) has two
  modes. `Mode=Circumscribed` measures the radius to the middle of a side,
  so the radius is `across_flats / 2` (M3 pocket 5.7 -> 2.85).
  `Mode=Inscribed` measures it to a corner, so the radius is
  `across_flats / sqrt(3)`, about `across_flats * 0.57735` (M3 pocket 5.7 ->
  3.291; M4 pocket 7.2 -> 4.157). Most CAD programs that size a hexagon by
  one radius use the corner.
- A nut that slides in from the side needs two flats running the way it
  slides, and a slot as wide as the pocket's across flats. `Rotate` the
  polygon 30 degrees if its flats face the wrong way.
- A pocket printed face down on the plate bridges cleanly. A pocket opening
  upward mid-print needs a pause to drop the nut in, or a side slot.

## 6. Counterbores and countersinks

Socket head cap screws (ISO 4762) and the counterbore that sinks the head
below the surface: diameter = head + about 1 mm, depth = head height + 0.3 mm.

| Thread | Head diameter | Head height | Counterbore diameter | Counterbore depth |
| --- | --- | --- | --- | --- |
| M2 | 3.8 | 2.0 | 4.8 | 2.3 |
| M2.5 | 4.5 | 2.5 | 5.5 | 2.8 |
| M3 | 5.5 | 3.0 | 6.5 | 3.3 |
| M4 | 7.0 | 4.0 | 8.0 | 4.3 |
| M5 | 8.5 | 5.0 | 9.5 | 5.3 |
| M6 | 10.0 | 6.0 | 11.0 | 6.3 |
| M8 | 13.0 | 8.0 | 14.0 | 8.3 |

Flat (countersunk) head screws (ISO 10642) have a 90 degree head. Model the
countersink as a cone whose top diameter is the head diameter + about 0.4 mm:

| Thread | Head diameter | Countersink top diameter |
| --- | --- | --- |
| M3 | 6.72 | 7.1 |
| M4 | 8.96 | 9.4 |
| M5 | 11.20 | 11.6 |
| M6 | 13.44 | 13.8 |

## 7. Screw length and engagement

```text
screw length >= clamped thickness (all parts the screw passes through, head side)
              + engagement (nut height, insert length, or 2 to 2.5 x diameter in plastic)
              - counterbore depth (the head sits lower by this much)
```

Round up to a length you can buy (M3: 6, 8, 10, 12, 16, 20 mm). In plastic
without an insert, 2 to 2.5 times the screw diameter of thread is a good
target; the screw tip must still clear the bottom of a blind hole.

## 8. Inch sizes

Clearance holes (inches):

| Screw | Major diameter | Close fit | Free fit |
| --- | --- | --- | --- |
| #4-40 | 0.112 | 0.116 | 0.1285 |
| #6-32 | 0.138 | 0.144 | 0.1495 |
| #8-32 | 0.164 | 0.1695 | 0.177 |
| #10-24, #10-32 | 0.190 | 0.196 | 0.201 |
| 1/4-20 | 0.250 | 0.257 | 0.266 |

Tap drills for plastics (75 percent thread, inches): #4-40 0.089, #6-32
0.1065, #8-32 0.136, #10-24 0.1495, #10-32 0.159, 1/4-20 0.201. In a printed
part use the free fit for clearance, and the tap drill plus about 0.004 to
0.008 in for a thread-forming screw.

## 9. Modeling the features in Rhino

- Model fasteners as simple stand-ins on a layer of their own (a cylinder
  for the shank, a cylinder or a hexagon for the head or nut) so you can see
  clashes with `Intersect`, `BooleanIntersection` or a section; never boolean
  them into the part.
- In Rhino, cut a hole with a cylinder that runs past both faces, then
  `BooleanDifference`. A counterbore is two cylinders: the large one from the
  top face down by the counterbore depth, the small one all the way through.
- A nut trap: `Polygon` (section 5) on the face the nut sits in, then
  `ExtrudeCrv` with `Solid=Yes`, starting 0.5 mm outside the face and
  running the pocket depth past it, then `BooleanDifference`.
- A heat-set insert boss: a `Cylinder` of the boss diameter, started 0.5 mm
  inside the wall or floor it grows from, joined with `BooleanUnion`; then a
  `Cylinder` of the insert hole from 0.5 mm above the boss top down the hole
  depth, and `BooleanDifference`.
- A countersink: `Revolve` a closed profile (the hole, then a 45 degree line
  out to the countersink diameter at the face, running 0.5 mm past it) about
  the hole's axis, and use the solid as the cutter. `Cone` and `Cylinder`
  joined with `BooleanUnion` do the same.
- A bought part placed as a block never cuts its own hole: the printed part
  gets its holes as cutters of its own, sized from the measured part plus the
  clearance.

## 10. Sources

- ISO 273 clearance holes: Albany County Fasteners chart (M1.6 to M3),
  Optimas tapping sizes (M3 to M6), Engineering ToolBox (M8).
- Tap drills: Optimas; Accu, "Tapping drill size chart".
- Nut traps, counterbores, countersinks: Printago, "How to add screw holes,
  heat-set inserts and nut traps to a 3D print"; University of York 3D print
  guidance; nut and screw standards ISO 4032, DIN 934, ISO 4762, ISO 10642.
- Thread-forming pilot: Prusa forum, "Here are the precise dimensions of
  screw holes and nut pockets"; Hubs, "How to assemble 3D printed parts with
  threaded fasteners"; Bambu Lab forum, "How to design screw holes for 3D
  printing" (engagement lengths).
- Heat-set inserts: QIDI guide to heat-set inserts (CNC Kitchen sizes, the
  4.2 mm test, length plus 1 mm); DigiKey Maker.io FreeCAD part 4 (1.6 mm
  wall); Accu heat-set insert pilot hole chart.
- Inch clearance and tap drills: SendCutSend clearance chart; eFunda tap
  drill chart; Little Machine Shop tap and clearance drill sizes.
