---
name: rhino3d-modeling
description: 'Expert 3D modeling in Rhino 8 and later for parts that must fit, bolt together and print: choosing between NURBS solids, extrusions, meshes and SubD; building solids with holes, pockets, shells, revolves and pipes; making many models at once (arrays, families of related parts, assemblies of blocks); and sizing parts that join, above all 3D printed parts (clearance, press and sliding fits, heat-set inserts, nut traps, screw clearance and pilot holes, counterbores, countersinks, elephant''s foot, teardrop holes) and printed parts joined to bought hardware with common fasteners. Use it whenever the user mentions Rhino or a .3dm, an assembly, a tolerance, a fit or clearance, a screw size such as M3 or #6-32, an insert or a nut, STL or 3MF export, or printing a part, even if they never say "modeling". For Rhino scripts or plugins, use rhino3d-scripts or rhino3d-plugins alongside it.'
---

# Rhino 3D Modeling

Model real parts in Rhino so that they print, fit together and bolt to the
hardware they were made for. This skill is the modeling knowledge;
`rhino3d-scripts` and `rhino3d-plugins` cover code.

## What to read for the task

| Task | Read |
| --- | --- |
| Size two parts that go together, or check a fit | Section 4, then `references/3d-printing-fits.md` |
| A screw, nut, insert or other fastener | Section 5, then `references/fasteners.md`; run `scripts/fit-calc.mjs` |
| Pick commands, object types, arrays, blocks, export checks | Sections 1 to 3 and 7, then `references/rhino-objects-and-commands.md` |
| Model from a sketch, a photo, a drawing or a bought part's file | Section 6 |
| Find the clearance a printer really needs | `references/3d-printing-fits.md`, section 7 (the fit test coupon) |

Read only what the task needs. The references have tables of contents.

`scripts/fit-calc.mjs` needs Node.js and nothing else. Run it from this
skill's folder: `node scripts/fit-calc.mjs screw M3`.

## 1. Pick the right kind of object

Rhino has points, curves, surfaces, polysurfaces, solids, light-weight
extrusions, meshes and SubD objects. For anything that must fit, bolt or
print:

- **Model in closed NURBS solids** (closed polysurfaces and capped
  extrusions). They hold exact sizes, take exact holes, fillets and
  chamfers, and booleans on them are reliable.
- **Use SubD for organic shape** (a grip, a sculpted cover), then `ToNURBS`
  before adding holes and fit features, which need exact geometry.
- **Treat meshes as an export or an input**, not a modeling base. A mesh has
  no true circles, so fit features cut into a mesh are approximate. Do the
  fits in NURBS; mesh last.

A surface has no thickness and an open polysurface has holes in its skin:
neither can be printed until it is closed (`Join`, `Cap`), and `What` or the
Properties panel says "closed".

## 2. How to model a part

1. **Units and tolerance first.** Millimeters with an absolute tolerance of
   0.01, or inches with 0.001. A tolerance coarser than a tenth of the
   smallest clearance in the model ruins that clearance.
2. **Place it on purpose.** Footprint centered on the origin, lowest face at
   z = 0, +Z up. Every part of an assembly shares those coordinates.
3. **Outside in.** The outer solid first, then what is added
   (`BooleanUnion`), then what is removed (`BooleanDifference`: holes,
   pockets, slots, the hollow inside), then rounded and chamfered edges last.
4. **Cutters overlap.** A cutter passes through or into the solid by a
   margin (0.5 mm is plenty); a face of a cutter never lies exactly on a face
   of the solid. Coplanar faces are the most common reason a boolean fails or
   leaves a skin.
5. **Hollow parts.** `Shell` a closed solid to a wall thickness, or subtract
   an inner solid smaller by the wall on each walled side.
6. **Fillets last and small.** Under half the shortest edge next to them,
   under the wall thickness, and under any corner radius they run along.
7. **One body, one layer**, named after the part (`Box::Lid`), so it can be
   hidden, selected and exported alone.
8. **Check before you trust it:** `What` (closed solid?), `ShowEdges` (no
   naked or non-manifold edges), `Check`, then `Distance` and `Radius` on
   every fit.

## 3. Many models: arrays, families and assemblies

"An array of models" means one of three jobs; settle which before modeling.

**Repeated features in one part** (a hole pattern, ribs, posts):

- `Array` (rows, columns, levels), `ArrayLinear`, `ArrayPolar`, `ArrayCrv`,
  `ArraySrf`, and `ArrayHole` / `ArrayHolePolar` for holes already in a
  solid.
- Array the cutter, then do one `BooleanDifference`, rather than cutting each
  copy by itself.

**A family of related parts** (the same bracket in four lengths, a set of
spacers):

- Drive every size from a few numbers and keep the arithmetic with the
  model (in the object names, a text note, or a table on its own layer), so a
  variant is an edit of one or two values.
- Lay the variants side by side, each on a layer named after it
  (`Spacer::10`, `Spacer::12`), and export each by layer.
- `Block`, `Insert` and `BlockEdit` for parts that repeat unchanged;
  history (`History`, or Record History on the status bar) for edits that
  should flow to copies; Grasshopper when the variants are many or follow a
  rule.

**An assembly** (several parts that go together):

- One layer per part; blocks or linked blocks (`Insert` with Link) for
  bought parts; `Worksession` to attach whole files.
- Place each part by a known point with typed coordinates (`Move`, `Orient`,
  `Orient3Pt`). A part 40 high that stands on z = 0 has its center at
  z = 20. Parts that rest on each other meet to the number.
- A bought part placed as a block never cuts its own hole: model the hole in
  the printed part as a cutter, sized from the bought part plus the
  clearance.
- Check clashes with `Intersect`, `BooleanIntersection` on copies, or a
  `ClippingPlane` section.

## 4. Parts that fit together

The words first, because they cause most fit mistakes:

- **Clearance** is the gap you design on purpose. **Per side** is the gap on
  one side; **diametral** (total) is twice that. This skill and most printing
  guides give it per side. Always say which.
- `opening = part + 2 x clearance` across a width or diameter;
  `radius = part radius + clearance`; a blind pocket adds the clearance once
  at its bottom.

Starting clearances per side, FDM with a 0.4 mm nozzle (resin: half or less,
see the reference):

| Fit | Per side | Feels like |
| --- | --- | --- |
| Press | 0 to 0.05 | Needs force; cracks FDM layers, so prefer crush ribs or glue |
| Snug | 0.10 to 0.15 | In by hand, no play |
| Removable | 0.20 | In and out by hand; the default when nobody names the fit |
| Sliding or turning | 0.30 to 0.40 | Slides, drawers, hinge pins |
| Printed in place | 0.40 to 0.50 | Moving parts printed already assembled |

The procedure:

1. Name the two parts and what the joint must do.
2. Keep one part nominal: a bought part, the one harder to reprint, or by
   default the one that goes in. Give **all** the clearance to the other.
3. Add clearance only across the directions it fits in. A slide fits across
   its width and thickness, not along its length; a face that ends flush gets
   no gap along it.
4. Compute and write the arithmetic down (a 10 mm peg, removable: hole
   radius 5 + 0.2 = 5.2).
5. Check the wall left around the opening (0.8 mm FDM at the least, 1.2 mm
   for strength, 1.6 mm around a heat-set insert). Grow the outside, never
   shrink the clearance, to fix a thin wall.
6. Add a 0.4 to 0.6 mm lead-in chamfer at the mouth (`ChamferEdge`), and a
   small 45 degree chamfer on edges that touch the build plate (elephant's
   foot).
7. Say which part got the clearance and how much per side, in a note on the
   model or the drawing.
8. When the fit matters, print the coupon in `references/3d-printing-fits.md`
   section 7 first and use what it shows.

What printing does to a size: vertical holes come out about 0.1 to 0.3 mm
small (add 0.1 to 0.2 to the diameter, or drill after); horizontal holes sag
at the top (model a teardrop, or drill); the first layers flare; heights
round to whole layers; long parts in warping materials shrink; parts are
weakest between layers, so orient loads along them.

`node scripts/fit-calc.mjs fit 10 --fit sliding` prints the opening for a
10 mm part, with the Rhino steps.

## 5. Joining with fasteners

The part a screw passes through gets a **clearance hole**; only the part
that holds the thread gets a **pilot hole, an insert or a nut**. Model from
the datasheet of the fastener you will buy, not from memory of "an M3".

| Joint | Use when | Model in the printed part |
| --- | --- | --- |
| Heat-set insert | Opened often; a clean metal thread | The maker's hole + 0.1 mm; depth = insert length + 1, or the screw's reach + 0.5 when that is deeper; boss = insert outer diameter + 2 x 1.6 |
| Thread-forming screw | Assembled a few times | A pilot a little over the tap drill (M3: 2.6 to 2.8) |
| Nut trap | Thread where an iron cannot reach | Hex pocket: nut across flats + 0.2, height + 0.2 |
| Screw and nut, or into a bought part | Clamping through | Clearance holes (ISO 273 medium for printed holes) |
| Counterbore or countersink | Head below the surface | Head + 1 mm across, head height + 0.3 deep; flat head: cone 90 degrees, head + 0.4 |

M3 at a glance (FDM, mm): clearance 3.4, tap 2.5, thread-forming pilot 2.6
to 2.8, nut pocket 5.7 across flats (hexagon radius 3.291) x 2.6 deep,
counterbore 6.5 x 3.3, countersink 7.1, M3 x 5.7 heat-set insert hole 4.1
and 6.7 deep in an 8 mm boss.

`node scripts/fit-calc.mjs screw M4 --plate 6` prints every size for one
screw, metric M2 to M8 or inch #4-40 to 1/4-20, with the Rhino steps that
cut them. `references/fasteners.md` has the tables and sources, screw
length, and engagement.

A nut pocket in Rhino: `Polygon` with `NumSides=6` and `Mode=Circumscribed`
takes the radius to the middle of a side, so the radius is simply
across flats / 2 (2.85 for a 5.7 pocket). With `Mode=Inscribed` the radius
runs to a corner: across flats / sqrt(3) (3.291). Turn it so two flats run
along the way a nut slides in, then `ExtrudeCrv` it as a solid cutter.

**A printed part joined to a bought part** (a board, an extrusion, a
bearing, a motor): the bought part is nominal. Take its sizes from its
datasheet or its model, put every clearance on the printed side, find out
the unit of any mesh you are given, and drill or ream a printed hole when a
bought pin or bearing needs it exact.

## 6. Working from sketches, drawings and other files

- **A sketch or photo.** Place it with `Picture` on the plane it shows, then
  `Scale` it by reference: pick two points a known distance apart and type
  that distance. One real size fixes the scale of everything else. Trace
  with `Polyline`, `Arc` and `Curve`, then rebuild with exact numbers where a
  fit or a fastener needs them; a traced line is never a fit size.
- **A drawing (PDF, DXF, SVG).** `Import` it, check one dimension with
  `Distance`, and fix the scale before modeling.
- **A bought part's model (STEP, STL, 3MF, OBJ).** `Import` it onto its own
  layer and measure it with `BoundingBox`, `Distance` and `Radius`. A STEP
  file keeps its unit; STL and OBJ carry no unit, so a 25.4 times or 1/25.4
  times error means the file was in the other unit. Keep it as a reference
  or a block: fit features are cut into your own NURBS part, never into the
  imported mesh.
- **What nobody gave.** Estimate missing sizes from proportions with round
  numbers, and list every estimate for the user to confirm before anything
  is printed.

## 7. Ready to print

1. `BoundingBox`: the size and the unit are what they should be.
2. Each part is one closed solid (`What`); `ShowEdges` shows no naked or
   non-manifold edges; `Check` and `SelBadObjects` find nothing.
3. Every fit and fastener feature measured (`Distance`, `Radius`).
4. Export per part (or one 3MF), selected by layer, with the mesh Detailed
   Controls set finer than the smallest clearance (about 0.01 mm maximum
   distance, edge to surface, for small parts). The document's tolerance
   does not control the export mesh.
5. Read the STL back and run `ShowEdges` on it, or let the slicer check it.

## 8. How to answer

When the user asks for sizes, give them so they can be checked:

- State the process, the units and whether clearances are per side.
- A table: feature, nominal, clearance or rule, the size to model, and
  where the number comes from.
- Say which part is nominal and which carries the clearance.
- Give the Rhino steps with the numbers typed in (`Cylinder`, center, radius,
  height; `BooleanDifference`), so the user can follow them exactly.
- Recommend a test print when a fit is tight, sliding, or in a material or
  printer the numbers were not made for. These are starting points, not
  guarantees.
