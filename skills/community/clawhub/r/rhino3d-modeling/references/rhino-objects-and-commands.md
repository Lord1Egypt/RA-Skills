# Rhino Objects and Commands

What each kind of Rhino object is, which commands make and change it, and
the commands for accuracy, arrays and print checks. Written for Rhino 8 and
later. The help pages cited are the Rhino 9 (Mac) help; every command here
also exists in Rhino 8 unless it says otherwise.

## Contents

1. Object types and when to use each
2. Accuracy: units, tolerance, input, snaps, CPlanes, Gumball
3. Curves
4. Surfaces from curves
5. Solids, polysurfaces and extrusions
6. Editing curves, surfaces and solids
7. Meshes
8. SubD
9. Transforms and arrays
10. Blocks and assemblies
11. Analysis and print checks
12. The interface in short
13. Sources

## 1. Object types and when to use each

| Object | What it is | Use it for | Printable as is |
| --- | --- | --- | --- |
| Point, PointCloud | One location; many locations | Placeholders, centers, imported scans | No |
| Curve, polycurve | NURBS "wire", open or closed; lines, arcs, circles, polylines, freeform | Profiles, rails, paths, outlines to extrude or revolve | No |
| Surface | A NURBS "stretchy sheet" with no thickness, U and V directions, trimmed or untrimmed | Freeform skins, patches between curves | No (no volume) |
| Polysurface | Two or more surfaces joined along their edges, open or closed | Mechanical parts made of faces | Only when closed |
| Solid | A closed surface or closed polysurface that encloses a volume | Every printable or machinable part | Yes, after meshing |
| Extrusion object | Light-weight: a planar profile, a direction and a length (Box, Cylinder, Tube, ExtrudeCrv) | Fast straight-sided parts in large numbers | Yes when capped |
| Mesh | Vertices, edges and polygon faces; a faceted approximation | STL, OBJ and 3MF exchange, scans, rendering, analysis | Yes when closed and manifold |
| SubD | Catmull-Clark subdivision surface built from vertices, edges and faces, pushed and pulled like clay | Organic, flowing shapes; quick concepts | After `ToNURBS` or meshing |

Choosing:

- **Mechanical parts that must fit** (brackets, boxes, holders, anything with
  screws): closed polysurface solids and extrusion objects. They hold exact
  sizes, take exact holes, fillets and chamfers, and booleans are reliable.
- **Organic or styled shapes** (grips, handles, sculpted covers): SubD, then
  `ToNURBS` to a solid so it can take exact holes and fit features.
- **Meshes** are for exchange (STL, OBJ, 3MF) and scans. A mesh has no exact
  circles or faces; do fit features in NURBS, then mesh last. Converting a
  mesh back to NURBS is hard; `QuadRemesh`, `ShrinkWrap`, SubD and `ToNURBS`
  are the reverse engineering route.

Anatomy terms that matter:

- **Degree**: 1 is straight, 2 can bend once (arcs, conics), 3 (cubic) bends
  twice and is the usual freeform degree. More control points, more shape.
- **Trimmed vs untrimmed**: a trimmed surface keeps its full underlying
  surface and hides the outside of its trim curves. `Untrim` restores it;
  `Properties` shows which it is. `MatchSrf` and `MergeSrf` take untrimmed
  edges only.
- **Seam**: where a closed surface meets itself (a revolve, a closed
  extrusion). **Singularity**: an edge collapsed to a point (a sphere's pole).
- **Naked edge**: an edge with a surface on one side only. A solid has none.
- **Control points** (F10 or `PointsOn`; F11 or Esc hides them) reshape
  curves and surfaces; `SolidPtOn` shows grip points on a polysurface.

## 2. Accuracy

- **Units and tolerance first.** Start from a template (`New`, for example
  "Small Objects - Millimeters"); set units and absolute tolerance in
  Document Properties before modeling. Use 0.001 for inches and 0.01 for
  millimeters. A tolerance coarser
  than the smallest clearance in the model ruins fits: keep the tolerance at
  most one tenth of the smallest gap.
- **Typed input.** Points at the command prompt: `x,y` or `x,y,z` with no
  spaces, `0` for the origin, `r` before a value for relative (`r10,0`),
  `<` for an angle (`10<45`), a number alone as a distance constraint for the
  next pick.
- **Object snaps** (Osnap): End, Near, Point, Mid, Cen, Int, Perp, Tan, Quad,
  Knot, Vertex. Persistent ones stay on; hold Shift and pick one for a one
  time snap; hold Alt to suspend them. **SmartTrack** gives temporary
  tracking lines. **Ortho** locks to 90 degree steps (hold Shift to toggle).
- **Construction planes**: each viewport has a CPlane; `AutoAlignCPlane`
  aligns it to a planar object; hold Ctrl while picking (Elevator Mode) to
  leave the CPlane along its Z.
- **Gumball**: move, rotate, scale, extrude faces and curves on screen; click
  a handle to type an exact value; F4 cycles its alignment (CPlane, Object,
  World); `GumballRelocate` moves its pivot; Snappy Dragging follows
  Osnaps.
- **Measure** with `Distance`, `Length`, `Radius`, `Angle`, `BoundingBox`,
  `Area`, `Volume`, `VolumeCentroid`, and `What` for a full description.

## 3. Curves

| Group | Commands |
| --- | --- |
| Lines and polylines | `Line`, `LineThroughPt`, `Polyline` (lines and arcs, Close option), `Polygon` (sides, center, edge or star), `Rectangle` (optional rounded corners) |
| Freeform | `Curve` (through control point locations), `InterpCrv` (through picked points), `InterpCrvOnSrf`, `HandleCurve`, `Sketch`, `Catenary` |
| Conics | `Arc`, `Circle` (center and radius, diameter, 2Point, 3Point, Tangent), `Ellipse`, `Conic`, `Parabola`, `Hyperbola` |
| Helix and spiral | `Helix`, `Spiral` (turns, pitch, axis) |
| From other curves | `Offset`, `Fillet`, `Chamfer`, `BlendCrv`, `Project`, `Pull`, `Intersect`, `DupEdge`, `DupBorder`, `Contour`, `Section` |

Tips: profiles to extrude or revolve should be closed and planar; check with
`What`. Use Grid Snap and typed coordinates for exact geometry, and turn grid
snap off for freeform curves. A curve made from joined segments (`Join`) is a
polycurve; `Explode` takes it apart.

## 4. Surfaces from curves

| Command | Makes |
| --- | --- |
| `ExtrudeCrv` | A curve driven in a straight line (Solid option caps a closed planar curve) |
| `Loft` | A skin through ribs (Normal, Loose, Straight Sections) |
| `Revolve` | A profile turned about an axis (FullCircle) |
| `RailRevolve` | A profile turned while following a rail |
| `Sweep1` | Sections along one rail (seam alignment: Natural) |
| `Sweep2` | Sections between two rails |
| `EdgeSrf` | A surface from 2, 3 or 4 edge curves |
| `NetworkSrf` | A surface from a grid of curves in two directions |
| `PlanarSrf` | A flat trimmed surface inside closed planar curves |
| `Patch` | A surface fitted through curves and points |

Inspect shape quality in the Monochrome or Arctic display modes, and with
Zebra and curvature analysis.

## 5. Solids, polysurfaces and extrusions

| Group | Commands |
| --- | --- |
| Single surface solids | `Sphere`, `Ellipsoid`, `Torus`, `SphereTangentToThreeSurfaces` |
| Polysurface solids | `Box`, `Cylinder`, `Cone`, `TruncatedCone`, `Pyramid`, `TruncatedPyramid`, `Paraboloid`, `Tube` (a cylinder with a concentric hole) |
| From curves | `ExtrudeCrv`, `ExtrudeCrvAlongCrv`, `ExtrudeCrvTapered`, `ExtrudeCrvToPoint`, `Pipe`, `Slab` (offset a polyline, extrude, cap) |
| From surfaces | `ExtrudeSrf`, `ExtrudeSrfAlongCrv`, `ExtrudeSrfTapered`, `ExtrudeSrfToPoint` |
| Onto other surfaces | `Boss` (extrude to a boundary, trim, join), `Rib`, `Fin`, `Ribbon` |
| Extrusion objects | `UseExtrusions` (make extrusions or polysurfaces), `ConvertExtrusion`, `SelExtrusion`; `Explode` turns one into a polysurface |
| Select | `SelPolysrf`, `SelClosedPolysrf`, `SelOpenPolysrf` |

## 6. Editing curves, surfaces and solids

| Task | Commands |
| --- | --- |
| Join and take apart | `Join` (touching curves into polycurves, surfaces into polysurfaces or solids), `Explode` |
| Cut | `Trim` (cut and delete), `Split` (cut, keep all), `Untrim` |
| Reshape | `PointsOn` (F10), `Rebuild` (point count and degree), Gumball on control points |
| Booleans | `BooleanUnion`, `BooleanDifference`, `BooleanIntersection`, `BooleanSplit` |
| Edges | `FilletEdge`, `ChamferEdge`, `BlendEdge` |
| Faces of a solid | `MoveFace`, `ExtrudeSrf` on a face, `OffsetSrf` (Solid option), `Shell` (hollow a solid to a wall thickness), `Cap` (close planar holes), `MergeAllFaces` |

Boolean hygiene:

- The cutter must pass clearly through or into the solid. Never let a face
  of the cutter lie exactly on a face of the solid: extend it past by a
  margin (0.1 to 1 mm). Coplanar faces are the most common cause of a failed
  or partial boolean.
- Both inputs must be closed, valid solids with normals pointing out. Check
  with `What`, `Check` and `ShowEdges` first.
- When a boolean fails, try the cutters one at a time, nudge the cutter by
  a fraction of the tolerance, or `MergeAllFaces` and try again.
- Fillet and chamfer after the booleans, and keep a fillet radius under half
  the shortest edge next to it and under the wall thickness.

## 7. Meshes

| Group | Commands |
| --- | --- |
| Draw | `MeshBox`, `MeshCylinder`, `MeshCone`, `MeshTruncatedCone`, `MeshSphere`, `MeshEllipsoid`, `MeshTorus`, `MeshPlane`, `3DFace`, `MeshFromLines`, `MeshPolyline` |
| From other objects | `Mesh` (NURBS to mesh, density controls), `PlanarMesh`, `MeshPatch`, `ApplyMesh`, `ApplyMeshUVN`, `QuadRemesh`, `ExtractRenderMesh` |
| Edit and repair | `MeshBooleanUnion` (and Difference, Intersection), `FillMeshHole`, `AlignVertices`, `MeshRepair` (a wizard of checks and fixes), `Weld`, `UnifyMeshNormals` |
| Back to NURBS | `ToNURBS`, `MeshToNURB` (one surface per face), `ShrinkWrap`, `QuadRemesh` then SubD |

Mesh export for printing: STL and 3MF are meshes. Rhino meshes a NURBS solid
on export; use the Detailed Controls and set the maximum distance, edge to
surface (about 0.01 mm for small printed parts, a tenth of the smallest
clearance) and leave the mesh tolerance tied to the document units. The
document's absolute tolerance does not control the export mesh.

## 8. SubD

- Create: `SubDBox`, `SubDCylinder`, `SubDSphere`, `3DFace` (Output=SubD),
  `SubDLoft`, `SubDSweep1`, `Revolve` from the SubD menu, `MultiPipe` (a
  network of curves into one smooth pipe), `ToSubD` (a mesh into a SubD).
- Edit: Gumball on faces, edges and vertices (Ctrl+Shift+click to pick
  them; double click for a loop), `InsertPoint`, `InsertEdge`, `Slide`,
  `Bridge`, `Fill`, `Crease`, `Bevel`, `Stitch`, `SubDExpandEdges`,
  `SubDFaceEdgeVertexToggle`, `Reflect` (live symmetry, which NURBS lacks).
- Display: Tab or `ToggleSubDDisplay` switches box and smooth mode.
- Out: `ToNURBS` for a NURBS polysurface (then holes and fits), `Mesh` for
  quads or triangles. Keep faces quads where you can; creases where a hard
  edge must stay sharp after conversion.

## 9. Transforms and arrays

| Task | Commands |
| --- | --- |
| Place | `Move` (type `0` for 0,0,0), `Copy` (keeps copying until Enter), `Rotate`, `Rotate3D`, `Mirror`, `Orient`, `Orient3Pt`, `OrientOnSrf`, `Align` |
| Size | `Scale` (by a factor, or by reference: pick two points, then type the new distance), `Scale1D`, `Scale2D`, `ScaleNU` |
| Deform | `Shear`, `Twist`, `Bend`, `Taper`, `Flow`, `Cage` |
| Arrays | `Array` (columns, rows, levels), `ArrayLinear` (one direction), `ArrayPolar` (around a center), `ArrayCrv` (along a path), `ArrayCrvOnSrf`, `ArraySrf` (rows and columns on a surface), `ArrayHole`, `ArrayHolePolar` (copies of a hole feature in a solid) |

Arrays copy whole objects. For a pattern of holes in one part, either array
the cutter and boolean once, or use `ArrayHole` on a hole already in the
solid.

## 10. Blocks and assemblies

- `Block` turns objects into a definition with a base point; `Insert` places
  instances; `BlockEdit` changes the definition and every instance follows.
  Use blocks for repeated hardware and for parts placed many times.
- Linked blocks (`Insert` with Link) show another `.3dm` and follow it when it
  changes; `Worksession` attaches whole files read only.
- `ExplodeBlock` or `Explode` turns an instance back into geometry.
- `Import` brings a STEP, STL, OBJ or 3MF file in as geometry; make it a
  block with `Block` when it is placed more than once.
- Keep one layer per part (`Assembly::Shelf`), named after the part, so a
  part can be selected, hidden and exported by layer.

## 11. Analysis and print checks

| Check | Command |
| --- | --- |
| Is it a closed solid? | `What` or the Properties panel: "closed polysurface" or "closed solid" |
| Open edges | `ShowEdges` with Naked Edges and Non-manifold Edges on |
| Bad geometry | `Check`, `SelBadObjects` |
| Open polysurfaces | `SelOpenPolysrf` |
| Sizes | `BoundingBox`, `Distance`, `Radius`, `Volume` |
| Clashes | `Intersect`, `BooleanIntersection` on copies, `ClippingPlane` sections |
| Thin walls | `Distance` across the wall, or a `ClippingPlane` section |
| Mesh health | `MeshRepair` (Check mesh), `ShowEdges` on the mesh, `UnifyMeshNormals`, `FillMeshHole` |

Print export routine:

1. Units and the model's size are right (`BoundingBox`).
2. Each part is one closed solid (`What`), with no naked or non-manifold
   edges (`ShowEdges`), and `Check` reports nothing.
3. Holes, fits and walls measured (`Distance`, `Radius`).
4. Each part on its own layer; export one STL or 3MF per part, or one 3MF
   with all parts, selected by layer.
5. Mesh with Detailed Controls (section 7); the export says when a mesh is
   not closed: stop and fix the solid.
6. Import the STL back and run `ShowEdges` on it, or check it in the slicer.
7. Lay the part flat on its best face in the slicer, not in Rhino, unless
   the orientation must be baked into the file.

## 12. The interface in short

- Commands are typed at the command prompt; options show in parentheses and
  are picked by typing their underlined letter. Enter, Spacebar or a right
  click repeats the last command; Esc cancels; F1 opens help for the running
  command; F2 opens the command history.
- Four viewports by default: Top, Front, Right and Perspective. Right drag
  rotates Perspective and pans the others; Shift + right drag pans
  Perspective; the wheel zooms; `Zoom` Extents finds a lost model.
- Display modes: Wireframe, Shaded, Rendered, Ghosted, X-Ray, Technical,
  Artistic, Arctic, Monochrome (Rhino 9 adds Concept). Arctic and Monochrome
  show form best.
- Selection: a left to right window takes what is inside; right to left
  crossing takes what it touches; Shift adds, Ctrl removes; Ctrl+Shift picks
  a face, edge or vertex; `SelAll`, `SelDup`, `SelLayer`, `SelName`,
  `SelLast`, `NamedSelections`, and selection filters by object type.
- Panels: Layers, Properties, Help, Display, Layouts, Rendering. Templates set
  units, grid and layers; `SaveAsTemplate` makes your own.

## 13. Sources

- Rhino User's Guide, rhino3d.com/docs/guides/user-guide/: The Rhino
  Interface; The Rhino UI in Detail; Rhino Objects; Navigation and Display;
  Object Selection; Accurate Modeling; Gumball Guide; Create Curves; Create
  Surfaces from Curves; Edit Curves and Surfaces; Working with SubD Objects;
  Transform Commands.
- Rhino 9 for Mac help, docs.mcneel.com/rhino/9mac/help/en-us/: seealso
  sak_curve, sak_polysurfaces, sak_solid, sak_extrude, sak_mesh, sak_array;
  information/rhinoobjects.
- McNeel wiki: STL information (wiki.mcneel.com/rhino/stlinfo) and closed
  solids FAQ (wiki.mcneel.com/rhino/faqclosedsolids).
- Commands not on those pages (`BooleanUnion`, `BooleanDifference`,
  `FilletEdge`, `ChamferEdge`, `Shell`, `MoveFace`, `Cap`, `What`, `Check`,
  `ShowEdges`, `Block`, `Insert`) are long standing Rhino commands; check F1
  help when an option matters.
