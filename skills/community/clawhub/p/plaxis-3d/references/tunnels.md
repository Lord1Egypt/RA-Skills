# Tunnels in PLAXIS 3D

Read before building, reviewing, staging or reading the results of a tunnel.

## The objects

A PLAXIS 3D tunnel (Tunnel designer) is one object in structures mode:

- **Origin** (`x`, `y`, `z`): where the cross-section starts on the start face. For a circular section PLAXIS puts it
  at the **invert** (lowest point): the centre is R higher. `describe_tunnels` gives `centre` for a circle.
- **Cross-section**: segments (arcs: radius, central angle; lines: length) in the plane of its two axes, and
  optional **sub-curves** inside it (e.g. a horizontal line for an invert slab) that split the inside into volumes.
  Axis 1 points to the right looking along the tunnel, axis 2 up.
- **Trajectory**: segments along the tunnel (length, start angle = gradient in degrees, up positive). Its axis 1 is
  the drive direction and axis 2 up. PLAXIS does **not** derive the trajectory from the cross-section's axes:
  `create_tunnel` sets both.
- **Lining** on the slice surfaces (one per cross-section segment, then one per sub-curve): plate (+ material),
  positive/negative interface, surface contraction, surface (grout) load.
- **Inside volumes** (one per region the sub-curves make), each with a soil material (none = the borehole soil).
- **Face planes** with a surface load: a face pressure.
- **Slicing** per trajectory segment (by slice length or number of slices) and a **phases definition**
  (TBM/NATM steps). Scripting cannot turn the phases definition into project phases: stage phase by phase
  with `stage_tunnel`, as practice does.

A change in structures mode reaches the model only after **generating** (`generate_tunnel`); `describe_tunnels`
says `needs_generation`. Mesh again afterwards.

In staged construction the tunnel becomes many pieces: plates `Plate_9_1`, soils `Soil_1_Soil_6_1`, contractions,
interfaces, face loads, water conditions. `describe_tunnels(staged=true)` (or with `phases`) groups them **by
slice** (stations from the origin along the trajectory) and **by face** (face 0 at the origin, face k at the end
of slice k-1), with active counts per phase. No mesh is needed.

## Building: `create_tunnel`

```json
{"name": "WB", "centre": [5.95, -120, -8.05], "direction": "y",
 "shape": {"circular": 3.45, "subcurves": [{"chord_height": 0.745}]},
 "length": 190,
 "lining": {"plate": "MmSegmentLining", "interfaces": true, "contraction": true},
 "face_load": true,
 "volumes": {"1": "InvertConcrete"},
 "slicing": {"slice_length": 1.5}}
```

- `direction`: "x", "y", "-x", "-y" or a plan vector [dx, dy]; a gradient is a trajectory segment's `start_angle`
  (`trajectory: [{"length": 100, "start_angle": 1.5}, {"length": 60, "start_angle": 1.5}]` instead of `length`).
  PLAXIS needs the path **C1 continuous**: straight segments in a row keep the same `start_angle`; a change of
  gradient or direction needs an arc segment between them. The cross-section stays vertical on a grade.
- A failed `create_tunnel` removes the half-built tunnel: an ungenerated tunnel anywhere in the model makes PLAXIS
  refuse staged construction for the whole model.
- `shape`: `{"circular": R}`, or `{"segments": [{"type": "arc", "radius", "central_angle"}, {"type": "line",
  "length", "relative_start_angle"}], "close": true | "symmetric"}`.
- `subcurves`: on a circle, `{"chord_height": h}` is a horizontal chord h above the invert. `create_tunnel` then
  builds the circle from arcs meeting exactly at the chord's ends (38.366° and 141.634° for R 3.45, h 0.745), which
  is what PLAXIS needs: a sub-curve ending part-way along a segment is refused at generation ("segments or
  subsections that must be intersected first"). Other sub-curves: `{"type": "line", "offset": [o1, o2], "angle",
  "length"}` in the section's axes.
- `lining` goes on the whole outline (not the sub-curves). PLAXIS lists slice surfaces in an order of its own,
  not the segments' (after a chord is added its surface sits among the outline's, e.g. index 2 of 5), and a
  script cannot tell which is which: for a partial lining, add the plates in Input's Tunnel designer.
- `volumes`: the inside volumes' materials by index. With one horizontal invert chord, volume 0 is above it and
  volume 1 the invert below it. **In staged construction the borehole's soil material still applies inside the
  tunnel**: the invert stays the surrounding soil until `stage_tunnel install` gives it its material in a phase.
- Twin tunnels: create each one; keep them apart (pieces of overlapping tunnels are shared and harder to stage).

## Staging: `stage_tunnel`

One call per phase and tunnel, by slice number (`describe_tunnels(staged=true)` lists them):

| Argument | Effect in the phase |
|---|---|
| `excavate: [slices]` | soils off, their water conditions dry (`dry=false` keeps the water) |
| `excavate_from: h` | only soils whose bottom is h m or more above the slice's invert (keeps an invert slab) |
| `install: {"slices", "below": h, "material"}` | soils under h m switched on, optionally with a new material (invert concrete); their water conditions dry too unless `dry=false` |
| `lining: [slices]` | plates and interfaces on |
| `contraction: {"slices", "value": C}` | surface contraction on, C in % |
| `face_pressure: {"face" or "slice", "value", "increment", "zref"}` | that face's load on, perpendicular (with `increment`: + vertical increment), other face loads off |

- Face pressure sign (checked in PLAXIS 3D 2025.1): a **negative** value pushes the face **forward along the
  trajectory**, the support pressure of a drive advancing from the origin; a **negative** `increment` adds to it
  per metre below `zref` (e.g. value −100 at the axis, increment −10). `"slice": i` is the face at the far end of
  slice i, the face just excavated.
- **The back face**: a tunnel that starts inside the soil (not at the model boundary) leaves face 0 open once
  slice 0 is excavated, and the model can collapse there. Start the tunnel at the boundary, or keep face 0
  supported (`face_pressure` with `"others_off": false` keeps it on, or stage a plate/load there).
- Every argument is checked before anything is written, and the phase is marked for calculation (a failed phase
  is otherwise skipped by `calculate()`).
- **Invert**: when a slice is excavated with `excavate_from` (keeping the invert volume), install the invert in
  the **same phase** (`install: {"slices": [i], "below": h, "material": "InvertConcrete"}`). Left as soil with a
  free top under the water table it lifts and the phase collapses ("Soil body collapses").
- **Contraction** against a very stiff invert concrete (E ~ 3e7) gives large tension in the lining; check the
  contraction value and the invert's stiffness when the hoop force comes out tensile.
- Once phases are calculated, PLAXIS stores staged values in every phase: restaging an earlier phase then does
  not reach the later ones (`stage_tunnel` says so in `later_phases_note`). Stage the change in each phase
  concerned, and recalculate from the earliest.
- A phase inherits the earlier phase: stage only what changes (e.g. phase n: excavate slice n, line slice n-2,
  face pressure at slice n). Then read back with `describe_tunnels(phases=[...])` to check the active counts.
- A TBM drive is many phases: build them with `create_phase` and one `stage_tunnel` each. Ask the user for the
  sequence (advance per phase, lining lag, contraction, face pressure) rather than guessing it.

## Results

Output names a structure after its parent: the staged pieces `Plate_9_1`, `Plate_9_2` are `Plate_9`.
`describe_tunnels(staged=true)` gives each slice's `output_plates`: pass them to `get_results` (lining forces
`Plate.N11`, `Plate.N22`, `Plate.M11`, `Plate.M22`, `Plate.Q13`, `Plate.Q23`, or `export_results`). A plate not
active in the phase is listed under `inactive`.

Which of 1 and 2 is the ring (hoop) direction follows the plates' local axes, which depend on how PLAXIS built
the surface: in a twin-tunnel test the hoop force was N22 (with M22 the ring moment) and N11 the longitudinal
force. Check before reporting: the hoop force is the large compressive one that varies around the ring, or view
the local axes in Input.
