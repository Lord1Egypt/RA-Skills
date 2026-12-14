# Staged construction and groundwater (PLAXIS 3D)

## How phases work

- Every phase except the initial phase has a `PreviousPhase`: its calculation starts from the stresses, displacements and state of that phase. The phases form a tree; branches (accidental cases, safety phases, alternatives) start from a chosen stage.
- The phase list order is not the construction order. Rebuild the chain from `PreviousPhase` and check that each phase follows the phase immediately before it in the intended sequence (e.g. "remove strut level 3" should follow "cast the slab that replaces it", not an earlier stage).
- **Staged values** (Active, Material, water conditions, flow boundaries, loads, prestress, model boundaries, the global water level) belong to a phase. A value that is not set in a phase is taken from the PreviousPhase, recursively. Raw per-phase reads in PLAXIS 3D may be null (not set in that phase) or explicit, depending on the model and how it was built; `read_values` with `phases` walks the PreviousPhase chain and gives the value that applies, with `inherited_from` naming the phase it was set in (`inherited=false` for the raw per-phase values; `list_objects(phase=...)` shows the raw ones). So:
  - a new phase (`create_phase`) inherits its parent's whole state: change only what differs;
  - inherited values follow a new parent when a phase is re-parented; explicit values stay as they are;
  - editing a phase does not change later phases that have their own explicit value. After editing, check the later phases and set or copy the value where it must still hold.
- `compare_phases` shows where each differing value was set (`set_in`).
- Use `copy_staging(..., fill_inherited=true)` to pin every value explicitly, e.g. before re-parenting a phase whose state must not change.
- PLAXIS keeps a phase's old `CalculationResult` after its parent changes, but those results came from the old parent: re-parented phases and their descendants must be recalculated before their results are used.

## The chain principle

Every phase carries forward everything from the previous phase and adds only its own changes:

- Once placed, a thing stays: walls, slabs, backfill, struts that are not yet removed, loads and interfaces remain active **with the same material** in later phases. A backfilled volume must not revert to the original soil.
- Once removed, it stays removed: an excavated volume stays inactive unless it is deliberately backfilled; a removed strut stays off.
- After building or editing the staging run `check_model(check="phase_chain", phases=[changed phases])` (or `"all"` for a full review; slow on big models). For each phase, every difference against its parent must be one that phase is meant to make (excavate, install or remove a support, cast, backfill, change water). Anything else, and any phase flagged as staged from a suspect parent, is a break in the chain.
- `compare_phases(phase_a, phase_b)` shows what differs between two specific phases, including phase settings (calculation type, pore pressure type, Deform settings).

## Typical phase sequence (bottom-up excavation or shaft)

A common pattern; the user's design decides the real sequence.

1. **Initial phase**: K0 procedure (or gravity loading for sloping ground), phreatic water level, no design approach.
2. **Wall installation and surcharge**: activate wall plates (or the shaft lining) and their interfaces, surcharge loads; sometimes a "wished-in-place" wall with its material changed from soil.
3. **First excavation**: often with `Deform.ResetDisplacementsToZero = true` so wall movements count from the start of excavation.
4. For each support level: **excavate** to a level below the support (deactivate the soil volumes, make their water Dry, update the water level or flow boundaries), then **install the support** (activate ring beams, struts, walers or slabs; set prestress).
5. **Final excavation level** and base slab or base grout.
6. **Permanent works and removal of temporary supports**: cast slabs, remove struts, backfill.
7. **Long-term** stage if needed (reduced long-term stiffness of concrete, drained parameters, long-term water level).

Name phases by what they do and the level (e.g. "Excavate to -8.5", "Install S2", "Remove S2"), so the user can check the sequence; follow the user's naming scheme if they have one.

## Activation and finding objects

- `set_active(objects, phases, active)` switches objects on or off in the listed phases and reads `Active` back per phase.
- Staged objects are split where other geometry cuts them: a soil layer volume crossed by a shaft becomes `Soil_1_1`, `Soil_1_Soil_5_1` ...; a wall panel crossed by slabs `Plate_3_1`, `Plate_3_2` ... Find them by position, e.g. the soil inside a shaft between two levels:
  `list_objects(kind="soil", x_range=[-14, 14], y_range=[-14, 14], z_range=[-8.5, -1.55], mode="inside", phase=..., compact=true)`.
  `mode="inside"` lists objects entirely in the box; `"intersects"` also those crossing it. The box of a curved volume is its bounding box: check the result is what you meant (count, levels).
- Names change after remeshing or geometry changes: re-find objects after either.
- The water conditions of a soil volume are named after it, with every `Soil_` replaced by `WaterConditions_`: `Soil_1_Soil_5_1` -> `WaterConditions_1_WaterConditions_5_1`. Handle them together.
- An object that is never active in any phase is worth reporting to the user (do not delete it unasked).

## Extending or adding a structure

1. Add the surface or line (`create(kind="surface"/"line", points=[...])`) and the structure on it (`create(kind="plate", on=[...], material=...)`), plus interfaces where needed (`create(kind="interface", on=[...], side="positive")` and `side="negative"`).
2. New staged pieces are inactive by default. Activate them in every phase where they should act (`set_active`), or copy the staging of an existing piece with `copy_staging(..., objects=[...])`.
3. Regenerate the mesh, re-find soil volumes by position, run the phase chain check and recalculate all phases.
4. In Output the new structure is a separate object: include it in exports and envelopes.

## Model boundaries

- Fixities of the model box are staged on `Deformations`: `BoundaryXMin`, `BoundaryXMax`, `BoundaryYMin`, `BoundaryYMax`, `BoundaryZMin`, `BoundaryZMax`, each `"free"`, `"normallyfixed"`, `"horizontallyfixed"`, `"verticallyfixed"` or `"fullyfixed"`. Usual: sides normally fixed, base fully fixed, top free.
- Flow conditions of the model box are staged on `GroundwaterFlow` with the same property names, each `"open"` or `"closed"` (they matter in flow and consolidation phases).
- Read both with `list_objects(kind="model_boundaries", phase=...)` or `read_values(paths=["Deformations", "GroundwaterFlow"], properties=[...], phases=[...])`; set with `set_values` per phase. Copy and compare them like other staged values (`kinds=["model_boundaries"]`).

## Groundwater

### Pore pressure calculation type (`PorePresCalcType`, per phase)

- `"Phreatic"`: pore pressures from a water level (the global water level, or levels assigned to soil volumes), hydrostatic below it.
- `"Steady state groundwater flow"`: PLAXIS first solves a steady-state flow problem using the phase's flow boundary conditions, model boundary flow conditions, permeabilities and interfaces active in flow, then the deformation. Useful for excavations with a head difference across a wall; much slower in 3D.
- `"Use pressures from previous phase"`: the phase keeps the pore pressures of its parent. Its own water conditions and flow boundaries are ignored, and PLAXIS may leave them at defaults; that is not a modelling error. Typical for support installation phases and branches where nothing changes hydraulically.
- Write the text values above; reads may return codes or lower-case text.

### Water levels

- In PLAXIS 3D the water level usually comes from the boreholes (`BoreholeWaterLevel_1`, built from each borehole's head) or from user water levels. `list_objects(kind="water_level")` lists them (in the mesh, flow conditions and staged construction modes). Make a user water level with `create(kind="water_level", points=[[x, y, z], ...])` (3+ points; it is a surface in plan).
- A soil volume follows a user water level in a phase through its water conditions: `set_values` on `WaterConditions_<n>` with `Conditions` `"customlevel"` and `Level` `{"ref": "UserWaterLevel_1"}` (both with the phase). Excavated volumes: `Conditions` `"dry"`. Water conditions are read back as PLAXIS's texts: globallevel, customlevel, head, userdefined, interpolate, dry, unsaturated, saturated.
- **Water lowered inside a walled pit:** walls (plates) do not cut the soil below their toe, so the soil inside and outside the pit is one volume there. To give the soil inside its own water condition, add a horizontal surface at the wall toe inside the pit (in structures mode), so the volumes are cut; then set the inside volumes to `customlevel` on the inside water level and the excavated ones to `dry`.
- The global water level of a phase is staged on `Water`: `read_values(paths=["Water"], properties=["GlobalWaterLevel"], phases=[...])`; set it with `set_values` (`{"ref": "<WaterLevel>"}`) in a phase, or with `run_command(command="setglobalwaterlevel", arguments=[{"ref": "<WaterLevel>"}, {"ref": "<Phase>"}])`.

### Water conditions of soil volumes

- Each soil volume has water conditions (named as above) with `Conditions` such as `"Global level"`, `"Dry"`, `"Head"` (with `Level`), `"User-defined"` (with `Pref`, `Pinc`, `RefPos`), and others. Values a condition does not use show as `"(not used)"` in comparisons and are not copied.
- Excavated (inactive) volumes are normally `"Dry"` in the phase they are excavated and later (cumulative). An inactive volume's water condition stays Dry; do not try to give it a head.
- Inside a dewatered shaft or excavation, the remaining soil below formation level often takes `"Head"` at the dewatered level (or follows a flow calculation); agree the approach with the user.
- **Setting `Conditions` can change `Active` in that phase** (PLAXIS behaviour: e.g. Global level on an inactive volume can switch it on; Dry can switch it off). After setting water conditions, read `Active` back and correct it if needed.

### Flow boundary conditions (steady-state phases)

- Surface flow boundaries (`create(kind="flow_bc", ...)`, listed with `list_objects(kind="flow_bc", phase=...)`) set heads or discharges on surfaces; always pass `phase`, or you see defaults rather than any construction phase. With steady-state flow, a practical excavation set-up is one horizontal surface per dig level carrying a flow boundary: in its excavation phase `Behaviour` "head" with `Href` at the dig level (active), and the previous level's boundary deactivated; the far boundaries stay open at the outside head. Remesh after adding flow boundaries.
- Staged properties: `Active`, `Behaviour` (`"Head"`, `"Closed"`, `"Seepage"`, inflow/outflow ...), `Distribution` and the values it uses (`Href` for a uniform head, increments with `Hinc`/`RefPos` where used). Read them back for every phase you changed: `read_values(paths=[...], properties=["Active", "Behaviour", "Distribution", "Href"], phases=[...])`.
- `set_values` adds a note when a value is not used by the boundary's current Behaviour/Distribution: set the Distribution as well.
- Common set-up: model base closed (or a head, if a permeable layer below sets it); far vertical boundaries open (at the groundwater head); the current excavation surface inside the walls at the dewatered level; seepage on exposed faces where relevant. Activate the excavation-surface boundary only in its own excavation phase.
- Wells (`create(kind="well", ...)`) and drains model pumping; check their `Behaviour`, `Qwell` or `h` per phase.

### Walls and flow

- A wall blocks flow only through interfaces along it that are active in flow (`ActiveInFlow`) and not `Permeable`; activating an interface in PLAXIS 3D makes it active in flow and impermeable by itself, so read both back. Whether the wall acts as a cut-off is a design decision: ask if it is not clear, and keep the choice consistent in every phase from wall installation onwards.

### Undrained behaviour

- Undrained soils (Undrained A/B/C) build excess pore pressures in plastic phases. `Deform.IgnoreUndrainedBehaviour = true` in a phase treats them as drained there. Long-term (drained) conditions usually need either a consolidation analysis or a separate drained model; agree the approach with the user.
