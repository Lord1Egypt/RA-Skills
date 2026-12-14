# Staged construction and groundwater

## How phases work

- Every phase except the initial phase has a `PreviousPhase`: its calculation starts from the stresses, displacements and state of that phase. The phases form a tree; branches (accidental cases, safety phases, alternatives) start from a chosen stage.
- The phase list order is not the construction order. Rebuild the chain from `PreviousPhase` and check that each phase follows the phase immediately before it in the intended sequence (e.g. "remove strut 3" should follow "cast the slab that replaces it", not an earlier stage).
- **Staged values** (Active, Material, water conditions, flow boundaries, loads, prestress) belong to a phase. A **null** staged value is not set in that phase: PLAXIS takes the value from the PreviousPhase, recursively. So:
  - a new phase (`create_phase`) inherits its parent's whole state: change only what differs;
  - unset values follow a new parent when a phase is re-parented; explicit values stay as they are;
  - editing a phase does not change later phases that have their own explicit value. After editing, check the later phases and set or copy the value where it must still hold.
- Use `copy_staging(..., fill_inherited=true)` to pin every value explicitly, e.g. before re-parenting a phase whose state must not change.
- PLAXIS keeps a phase's old `CalculationResult` after its parent changes, but those results came from the old parent: re-parented phases and their descendants must be recalculated before their results are used.

## The chain principle

Every phase carries forward everything from the previous phase and adds only its own changes:

- Once placed, a thing stays: walls, slabs, backfill, struts that are not yet removed, loads and interfaces remain active **with the same material** in later phases. A backfilled cluster must not revert to the original soil.
- Once removed, it stays removed: an excavated cluster stays inactive unless it is deliberately backfilled; a removed strut stays off.
- After building or editing the staging run `check_model(check="phase_chain", phases=[changed phases])` (or `"all"` for a full review). For each phase, every difference against its parent must be one that phase is meant to make (excavate, install or remove a support, cast, backfill, change water). Anything else, and any phase flagged as staged from a suspect parent, is a break in the chain.
- `compare_phases(phase_a, phase_b)` shows what differs between two specific phases, including phase settings (calculation type, pore pressure type, Deform settings).

## Typical phase sequence (bottom-up excavation)

A common pattern; the user's design decides the real sequence.

1. **Initial phase**: K0 procedure (or gravity loading for sloping ground), phreatic water level, no design approach.
2. **Wall installation and surcharge**: activate wall plates and interfaces, surcharge loads.
3. **First excavation**: often with `Deform.ResetDisplacementsToZero = true` so wall movements count from the start of excavation.
4. For each support level: **excavate** to a level below the support (deactivate the soil clusters, make their water Dry, update the water level or flow boundaries), then **install the support** (activate the strut or anchor, set prestress).
5. **Final excavation level**; sometimes an over-excavation allowance as a separate stage.
6. **Permanent works and removal of temporary supports**: cast slabs, remove struts, backfill.
7. **Long-term** stage if needed (e.g. reduced long-term stiffness of concrete, drained parameters, long-term water level).

Name phases by what they do and the level (e.g. "Excavate to -8.5", "Install S2", "Remove S2"), so the user can check the sequence; follow the user's naming scheme if they have one.

## Activation

- `set_active(objects, phases, active)` switches objects on or off in the listed phases and reads `Active` back per phase. On a geometric line or polygon it switches every feature on it (plate, interfaces, loads on that line), and also any groundwater flow boundary on the line (a seepage boundary by default) and the interfaces' `ActiveInFlow`/`Permeable`. For a wall inside the model, switch those flow boundaries off again (or activate the plate and interfaces instead), and decide whether the interfaces should block flow.
- Soil clusters: find them by geometry, e.g. `list_objects(kind="soil", x_range=[x_left_wall, x_right_wall], y_range=[new_level, previous_level], mode="inside", phase=..., compact=true)`. Cluster names change after remeshing.
- A soil cluster `Soil_i_j` and its water conditions `WaterConditions_i_j` share the suffix: handle them together.
- An object that is never active in any phase is worth reporting to the user (do not delete it unasked).

## Extending a structure (e.g. lowering a wall toe)

1. Add the geometry (`create(kind="line", ...)`) and the structure on it (`create(kind="plate", on=[...], material=...)`), plus interfaces on both sides (`create(kind="interface", on=[...], side="positive")` and `side="negative"`).
2. New pieces read null (inherited) in every phase, which for a new object means its default (usually inactive). Activate them in every phase where the existing wall is active (`set_active`), or copy the staging of an existing piece with `copy_staging(..., objects=[...])`. Check interface `ActiveInFlow`/`Permeable` match the existing wall.
3. Regenerate the mesh, re-find soil clusters by geometry, run the phase chain check and recalculate all phases.
4. In Output the extension is a separate structure (e.g. `Plate_7` below `Plate_1`): export both and join them top to bottom.

## Groundwater

### Pore pressure calculation type (`PorePresCalcType`, per phase)

- `"Phreatic"`: pore pressures from a water level (the global water level or water levels assigned to clusters), hydrostatic below it.
- `"Steady state groundwater flow"`: PLAXIS first solves a steady-state flow problem using the phase's flow boundary conditions, permeabilities and interfaces active in flow, then the deformation. Useful for excavations with a head difference across a wall.
- `"Use pressures from previous phase"`: the phase keeps the pore pressures of its parent. Its own water conditions and flow boundaries are ignored, and PLAXIS may leave them at defaults; that is not a modelling error. Typical for support installation phases and branches where nothing changes hydraulically.
- Write the text values above; reads may return numeric codes.

### Water conditions of clusters

- Initial water table: the simplest is the borehole's head (`set_values(changes=[{"path": "Borehole_1", "property": "Head", "value": -2}])` in soil mode); PLAXIS makes it `BoreholeWaterLevel_1`, the initial phase's global water level. Several boreholes with different heads give an interpolated level. For a level of any shape, create a user water level (`create(kind="water_level", ...)`) and make it the phase's global water level (`run_command(command="setglobalwaterlevel", arguments=[{"ref": "UserWaterLevel_1"}, {"ref": "InitialPhase"}])`; compared as kind `global_water`). Read it back with `list_objects(kind="water_level")`.
- Each cluster has `WaterConditions_i_j` with `Conditions` such as `"Global level"`, `"Dry"`, `"Head"` (with a reference level), and others.
- Excavated (inactive) clusters are normally `"Dry"` in the phase they are excavated and later (cumulative). An inactive cluster's water condition stays Dry; do not try to give it a head.
- **Setting `Conditions` can change `Active` in that phase** (PLAXIS behaviour: e.g. Global level on an inactive cluster can switch it on; Dry can switch it off). After setting water conditions, read `Active` back and correct it if needed.

### Global water level

- The phase's global water level is staged on the `Water` object: read it with `read_values(paths=["Water"], properties=["GlobalWaterLevel"], phases=[...])`.
- Set it with `set_values` on that property in a phase, or with `run_command(command="setglobalwaterlevel", arguments=[{"ref": "<WaterLevel>"}, {"ref": "<Phase>"}])`. Water levels are listed with `list_objects(kind="water_level")`. Water level names take letters, digits and underscores only (`WL_111_5`).
- Steady-state flow can also be driven by water levels instead of explicit head boundaries: a user water level per excavation stage (e.g. at the excavation level inside the wall, rising to the original level at the far boundary), set as the phase's global water level, with the model boundaries `Open` where the head comes from the water level and `Closed` where no flow crosses (the symmetry axis of a half model: `GroundwaterFlow` `BoundaryXMin` `"Closed"`; usually the base). No flow boundary is needed on the excavation surface in this approach: the water level sets the head in the soil below it. State which approach you use and why, and check the outcome after calculating: read the groundwater head or pore pressures in Output (`list_result_types(group="Soil", contains="head")`, then `get_results(..., along=[[x1, y], [x2, y]])`) at the excavation base and outside the wall.

### Flow boundary conditions (steady-state phases)

- PLAXIS creates a flow boundary object (`GWFlowBaseBC_n`) on every geometry line segment, inside the model too; they act only where made active. Activating a geometric line activates the one on it (as seepage): switch those off inside the model unless wanted. The model's outer boundaries are set separately on `GroundwaterFlow` (`BoundaryXMin`, `BoundaryXMax`, `BoundaryYMin`, `BoundaryYMax`: `"Open"`/`"Closed"` per phase, kind `flow_model_bc` in the checks); an active flow boundary on an outer line takes precedence there.
- List them per phase: `list_objects(kind="flow_bc", phase=...)`; always pass `phase`, or you see defaults rather than any construction phase. It shows each boundary's `Behaviour`, `Distribution`, the values those use, and for boundaries that use values the segment's `start` and `end` points.
- Staged properties: `Active`, `Behaviour` (`"Head"`, `"Closed"`, `"Seepage"`, ...), `Distribution`, and the values the distribution uses:
  - `"Uniform"`: one head `Href` along the whole segment;
  - `"Start/end values"`: `h_start` at the segment's start point and `h_end` at its end point, varying linearly in between;
  - `"Increment"` (`Href`, `Hinc`, `RefPos`): rarely needed; agree it with the user and check PLAXIS's manual first. `RefPos` is only used by this distribution, so ignore its value otherwise.
  - The start/end values and the segment's end coordinates are lower-case properties (`h_start`, `h_end`, `q_start`, `q_end`, `x_start`, `y_start`, `x_end`, `y_end`), staged like the others.
- **A head that changes along a segment always uses "Start/end values"**: sloping ground surface, a water table changing from one side to the other, any increase along the line. Never pick one constant `Href` for such a segment.
  - Typical case: the ground surface between two walls before excavation, e.g. 9.5 at the left wall to 9.3 at the right wall, so the head joins the heads on each side without a jump.
  - Find which end is "start" first: `list_objects(kind="flow_bc", phase=...)` gives `start` and `end` as {x, y}. `h_start` belongs to `start`.
  - If the direction or either head is not clear, ask the user. Do not fall back to a constant head.
  - Set them in one `set_values` call, in this order: `Behaviour` `"Head"`, `Distribution` `"Start/end values"`, `h_start`, `h_end` (each with the phase). PLAXIS reads the distribution back as `"start/endvalues"`.
- `set_values` adds a note when a value is not used by the boundary's current Behaviour/Distribution (e.g. `h_start` on a uniform boundary): set the Distribution as well.
- Common set-up: model base closed (or head, if a permeable layer below sets it); far vertical boundaries and ground surface outside the excavation at the groundwater head; the current excavation surface inside the walls at the excavation (dewatered) level; seepage on exposed faces where relevant. Activate the excavation-surface boundary only in its own excavation phase.
- New boundary objects (e.g. after adding a split line) read null in older phases; deactivate them there explicitly if their default would be active.
- Read back `Active`, `Behaviour`, `Distribution` and the values it uses (`Href`, or `h_start` and `h_end`) for every phase you changed: `read_values(paths=[...], properties=["Active", "Behaviour", "Distribution", "Href", "h_start", "h_end"], phases=[...])`.
- `compare_phases`, `check_model(check="phase_chain")` and `copy_staging` include `Distribution` and the start/end values. A value the boundary does not use in a phase shows as `"(not used)"` and is not copied.

### Walls and flow

- In PLAXIS 2D plates have no flow property: a wall blocks flow only through interfaces along it that are active in flow (`ActiveInFlow`) and not `Permeable`. Whether the wall acts as a cut-off is a design decision: ask if it is not clear, and keep the choice consistent in every phase from wall installation onwards.

### Undrained behaviour

- Undrained soils (Undrained A/B/C) build excess pore pressures in plastic phases. `Deform.IgnoreUndrainedBehaviour = true` in a phase treats them as drained there. Long-term (drained) conditions usually need either a consolidation analysis or a separate drained model; agree the approach with the user.
