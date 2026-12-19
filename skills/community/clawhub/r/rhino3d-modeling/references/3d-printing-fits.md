# Fits for 3D Printed Parts

How to size two parts that must go together when one or both are 3D printed.
Every number here is a starting point for a well tuned printer, not a
guarantee. When a fit matters, print the test coupon at the end of this file
first and read the right clearance off it.

## Contents

1. Words: tolerance, clearance, per side
2. Starting clearances by fit and process
3. The sizing procedure
4. Worked examples
5. What printing does to a dimension
6. Rules for walls, holes and overhangs
7. The fit test coupon
8. Sources

## 1. Words: tolerance, clearance, per side

- **Tolerance** is how far a printed size can drift from the model. Desktop
  FDM usually holds about +/-0.15 to +/-0.5 mm, resin (SLA, MSLA) about
  +/-0.05 to +/-0.15 mm. A well calibrated FDM printer holds about +/-0.1 to
  +/-0.2 mm in practice.
- **Clearance** is the gap you design on purpose between two parts so they
  fit, slide, turn or come apart.
- **Per side** (radial) clearance is the gap on one side of the part.
  **Diametral** (total) clearance is the gap across the whole width, so it is
  twice the per side number. Most printing guides, and this skill, give
  clearance **per side**. Always say which one you mean, because mixing them
  up halves or doubles the gap.

```text
opening = part + 2 * clearance_per_side     (across a width or a diameter)
radius  = part_radius + clearance_per_side  (one side only, so once)
depth   = part_length + clearance_per_side  (a blind pocket: only the bottom gets a gap)
```

## 2. Starting clearances by fit and process

Per side, in millimeters, for a 0.4 mm nozzle with tuned flow, and for
resin printers. Inches: divide by 25.4 (0.2 mm = 0.008 in).

| Fit | What it does | FDM per side | Resin per side |
| --- | --- | --- | --- |
| Press (interference) | Pushed in with force, stays put | 0 to 0.05 | 0 to 0.03 |
| Snug (location) | Goes in by hand, holds its place, no play | 0.10 to 0.15 | 0.05 |
| Removable (slip) | Goes in and comes out by hand | 0.20 | 0.05 to 0.10 |
| Sliding or turning | Moves freely: a slide, a drawer, a hinge pin | 0.30 to 0.40 | 0.10 to 0.15 |
| Printed in place | Moving parts printed already assembled | 0.40 to 0.50 | 0.15 to 0.25 |

Notes:

- 0.2 mm per side (0.008 in) is a sound default when nobody names the fit:
  most tuned printers make a removable fit with it.
- Prusa's guidance for movable parts is at least 0.3 mm. Some printers
  (Ultimaker class) run tight and need 0.1 mm more than the table.
- A press fit in FDM is unreliable: a printed part is not a solid block and
  cracks along its layers. Prefer a snug fit with crush ribs (thin ribs on
  the hole wall that deform) or glue, or a heat-set insert.
- Larger contact areas need more clearance than a small pin: the errors of a
  long face add up. Use the upper end of a range for faces longer than
  about 50 mm.
- Material matters: ABS, ASA and nylon shrink and warp more than PLA and
  PETG; flexible filament (TPU) needs more clearance to slide and less to
  grip.

## 3. The sizing procedure

Use it for any pair: peg and hole, tongue and groove, lid and box, part and
pocket, slide and slot.

1. **Name the two parts and the fit.** Which part goes into which, and what
   the joint must do (press, snug, removable, sliding, printed in place).
2. **Pick the nominal part.** The part whose size is fixed stays at its true
   size: a bought part (a bearing, a magnet, a screw, a board), the part that
   is harder to reprint, or by default the one that goes in. All the
   clearance goes on the other part. Do not split the clearance between two
   printed parts unless both must stay at a stated size; one part carrying
   the whole gap is easier to check and to adjust.
3. **Add clearance only across the directions it fits in.** A peg in a hole
   fits across its diameter. A slide in a slot fits across width and
   thickness, but its length runs out of the slot. A blind pocket adds the
   gap once at the bottom. A face that must end flush (a lid flush with a
   wall) gets no gap along that face.
4. **Compute** with the formulas of section 1, and write the arithmetic down
   next to the size (`10 + 2 * 0.2 = 10.4`), in an object name or a note on
   the model, so the next person sees where a number came from.
5. **Check what is left.** After the opening grows, the wall around it must
   still be at least the minimum wall (section 6). If it is not, grow the
   outside, not the clearance.
6. **Add lead-ins and fix first-layer flare.** A 0.4 to 0.6 mm chamfer at the
   mouth of a hole or slot helps the part find its way in. The edge of a part
   that touches the build plate gets a small 45 degree chamfer (section 5).
7. **Say which part got the clearance** in a note on the model or the
   drawing, with the number per side. That is what the next person needs
   when the fit is wrong.
8. **Test** when it matters: print the coupon (section 7) in the same
   material, orientation and printer, then use the clearance that felt right.

## 4. Worked examples

### Peg in a hole, removable, FDM

- Peg: diameter 10.0 mm, kept nominal.
- Clearance: 0.20 mm per side.
- Hole: 10.0 + 2 * 0.20 = 10.4 mm diameter, so `radius: (5 + 0.2)mm`.

### Slide in a T slot, flush when inserted, FDM

The bottom slide of a hollow box enters a T shaped slot and ends flush with
the box. Clearance 0.2 mm (0.008 in) per side, all on the slot.

| Feature | Slide (nominal) | Slot (opening) |
| --- | --- | --- |
| Stem width, in the slit of the bottom wall | 20.0 | 20.0 + 2 * 0.2 = 20.4 |
| Stem height | 3.0, equal to the bottom wall, so the underside is flush | 3.0: the flush face sets it, no gap |
| Flange width, inside the box | 30.0 | 30.0 + 2 * 0.2 = 30.4 |
| Flange height | 2.0, rests on the wall | 2.0 + 0.2 = 2.2: the gap goes on its top face only |
| Length | 40.0, ends flush | 40.0, no gap along the length |

When the slide must sit flush with an outside face, put the clearance inside
the box, never on the outside face, or the flush line steps.

### Lid in a groove, sliding, FDM

A lid slides into two grooves 2.0 mm wide, 1.5 mm deep, on both sides of a
60.0 mm opening. Box is nominal; the lid carries the clearance.

- Lid edge thickness: 2.0 - 2 * 0.35 = 1.3 mm.
- Lid width across the grooves: 60.0 + 2 * 1.5 - 2 * 0.35 = 62.3 mm.
- The lid's sliding edges get 0.4 mm chamfers so they enter the groove.

### Printed part on a bought part

A printed bracket on a 2020 aluminum extrusion: the extrusion and its M5
slot nuts are nominal. The bracket's holes are M5 clearance holes (5.5 mm,
`references/fasteners.md`), the bracket's slot key is 6.0 - 2 * 0.15 =
5.7 mm wide for a snug key in a 6 mm slot.

## 5. What printing does to a dimension

- **Vertical holes print small.** A hole whose axis runs along Z is laid
  down as a polygon and the line squeezes inward, so it comes out about 0.1
  to 0.3 mm under size, more for small holes. Add 0.1 to 0.2 mm to the
  diameter, or turn on the slicer's hole compensation, or drill or ream the
  hole after printing when it is critical.
- **Horizontal holes sag.** A hole whose axis lies flat has a ceiling that
  prints as a bridge and droops. Model it as a teardrop (a circle with a 45
  degree point at the top) or with a flat top, or drill it after printing.
- **Elephant's foot.** The first layers are squashed onto the plate and flare
  out. Put a 45 degree chamfer or a small round, about 0.3 to 0.6 mm, on every
  edge that touches the plate where a fit or an outside size matters.
- **Layers round heights.** A height prints as whole layers. Make mating
  heights and steps multiples of the layer height (0.2 mm layers: 3.2 mm,
  not 3.15 mm).
- **Shrink and warp.** Long parts in ABS, ASA, nylon and other warping
  materials come out shorter. Scale them in the slicer after a test, or add
  more clearance along the long axis.
- **Strength runs along layers.** A printed part is weakest between its
  layers. Orient a part so screws, snap arms and loads pull along the layers,
  not across them.

## 6. Rules for walls, holes and overhangs

| Rule | FDM | Resin |
| --- | --- | --- |
| Smallest wall | 0.8 mm; 1.2 mm (three lines of a 0.4 mm nozzle) for strength | 0.5 mm |
| Wall widths | multiples of the line width (0.4, 0.8, 1.2, 1.6 mm) | free |
| Smallest hole that prints round | about 2 mm | about 0.5 mm |
| Overhang without support | 45 degrees from vertical | depends on supports |
| Bridge without support | about 5 to 10 mm | not applicable |
| Space between holes, and hole to edge | 1.5 to 2 times the wall thickness | same |
| Wall around a heat-set insert | 1.6 mm at least | heat-set inserts need a thermoplastic |

Ribs that stiffen a thin wall are 50 to 75 percent of that wall's thickness.

## 7. The fit test coupon

A plate with five 10 mm holes that open by 0.10, 0.15, 0.20, 0.25 and 0.30 mm
per side, left to right, and one 10 mm peg with a chamfered foot. Print both
flat, try the peg in each hole, and keep the clearance of the hole that gives
the fit you want.

Build it in Rhino, in a millimeter file with an absolute tolerance of 0.01:

1. **Plate.** `Box`: first corner `-42.5,-10,0`, other corner `42.5,10`,
   height `4` (85 x 20 x 4 mm).
2. **Cutters.** `Cylinder` five times, each with its base center at z = -0.5
   and a height of `5`, so it runs 0.5 mm past both faces:

   | Hole | Base center | Radius |
   | --- | --- | --- |
   | 0.10 | `-32,0,-0.5` | 5.10 |
   | 0.15 | `-16,0,-0.5` | 5.15 |
   | 0.20 | `0,0,-0.5` | 5.20 |
   | 0.25 | `16,0,-0.5` | 5.25 |
   | 0.30 | `32,0,-0.5` | 5.30 |

3. **Mark the tight end.** One more `Box` through the left end: first corner
   `-43,-11,-0.5`, other corner `-40.5,-8`, height `5`, so a corner notch
   shows which end holds the 0.10 hole.
4. `BooleanDifference`: pick the plate, then the five cylinders and the
   notch box.
5. **Peg.** `Cylinder`: base center `0,25,0`, radius `5`, height `12`.
6. `ChamferEdge` 0.4 mm on the bottom edges of the plate and the peg (the
   edges that touch the build plate).
7. `What` says both are closed solids; `Radius` on each hole reads its
   radius.
8. Export each as STL or 3MF (`references/rhino-objects-and-commands.md`,
   section 11).

Change the nominal (here 10 mm) to the size of the real joint, and the step
(0.05 mm) to the range you are unsure about. For a slide, cut rectangular
slots with `Box` in place of the cylinders and add the clearance to the
slot's width and height twice.

## 8. Sources

- Clearance per side and the 0.2 / 0.3 / 0.4 mm steps: University of the
  Arts London, Digital Fabrication Lab, "Design the clearance and tolerance"
  (wiki.cci.arts.ac.uk).
- Movable parts at least 0.3 mm, elephant foot compensation: Prusa Knowledge
  Base, "Modeling with 3D printing in mind" (help.prusa3d.com).
- Tolerance ranges by process: Snapmaker, "3D Printing Tolerances Explained";
  Sovol, "FDM 3D Printing Tolerances and Clearances".
- Elephant's foot chamfer, drilling critical holes: Hubs, "How to design
  parts for FDM 3D printing" (hubs.com).
- 45 degree overhangs, minimum walls: UltiMaker, "Design for FFF 3D
  printing"; EdUHK 3D printing design talk; Wevolver DfAM guide.
- Teardrop holes: Makerverse FDM design guide; Snapmaker 45 degree rule.
- Resin fits: Boston University EPIC, "SLA Tolerances"; Formlabs, "3D
  printing tolerances for engineering fits".
