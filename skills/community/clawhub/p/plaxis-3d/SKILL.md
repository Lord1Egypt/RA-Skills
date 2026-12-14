---
name: plaxis-3d
description: Build, inspect, change, calculate and read results of PLAXIS 3D models through the plaxis-3d MCP tools, which drive PLAXIS 3D Input and Output. Covers boreholes, soil volumes, surfaces, plates, beams, embedded beams, anchors, loads, meshing, staged construction and phase inheritance, model boundaries, groundwater (water levels, water conditions, flow boundaries), shafts, tunnels (lining, slicing, TBM staging), deep excavations with struts or anchors, Eurocode 7 design approaches (DA1 C1/C2, partial factors, material links), support failure cases, safety phases, and results such as plate and beam forces, envelopes, displacements, values at points and along lines, CSV exports and plots. Use whenever the user mentions PLAXIS 3D, a .p3d project, shafts, tunnels, phases, excavation stages, struts, wall forces or deflections, design approaches or factor of safety in PLAXIS 3D. For PLAXIS 2D (.p2dx) use the plaxis-2d skill.
---

> PLAXIS is a trademark of its owner. This skill and the plaxis-3d server are unofficial.

# PLAXIS 3D

You drive a live PLAXIS 3D session through one MCP server, `plaxis-3d`. It talks to two programs:

- **PLAXIS 3D Input**: the model (soil, structures, mesh, phases) and the calculation.
- **PLAXIS 3D Output**: the results of a saved, calculated project.

Tools that exist on both sides take `target="input"` or `target="output"`. The server connects by itself on first use; `status` shows both sides, the working directory and any running job.

## Reference files (read when the task needs them)

- `references/staged-construction-and-water.md`: read before creating, editing or reviewing phases, activation, model boundaries, water levels, water conditions, flow boundaries or pore pressure settings.
- `references/modelling-practice.md`: read before building or reviewing a model (soil, surfaces and volumes, walls, slabs, struts, anchors, piles, interfaces, loads, mesh, numerical control).
- `references/design-approaches.md`: read before setting up or checking Eurocode 7 design approaches, accidental (support failure) cases or safety phases.
- `references/results.md`: read before extracting, exporting, combining or plotting results in Output.
- `references/checks.md`: read before calculating, and before reporting results as final.
- `references/tunnels.md`: read before building, reviewing, staging or reading results of a tunnel (Tunnel designer).

## Golden rules

1. **Work on a copy and never overwrite without being asked.** Before the first edit, confirm with the user that the open project is a working copy, or save a copy first with `save_project(path=...)` under a new name. A 3D project folder (`.p3dat`) with results can be several GB: say so before copying one, and prefer a local folder over a synced one. Do not save in place, calculate, delete phases or start a new project unless the user asked for it. Tools marked destructive (`new_project`, `open_project`, `close_project`, `delete_phase`, `run_command`) can lose work: opening another project drops unsaved changes in that program.
2. **Read before you write.** Understand the model first (see "Understand a model"). Never guess object names. In staged construction PLAXIS 3D splits every feature where other geometry cuts it: a plate made on `Polygon_3` is `Plate_3`, staged as `Plate_3_1`, `Plate_3_2` ...; soil volumes are `Soil_1_1`, `Soil_1_Soil_5_1` ...; the numbers change when geometry or the mesh is regenerated. Find objects by position (`list_objects` with `x_range`/`y_range`/`z_range`) rather than by names you remember.
3. **Coordinates are `[x, y, z]`, z up.** Every point, box, zoom and section takes three values; two are refused.
4. **Object values are passed as `{"ref": "<name>"}`.** A bare string is sent as text (object *lists* such as `set_active` `objects` or `get_results` `objects` take plain names). `{"value": {"ref": "Backfill"}}` assigns a material; `"Backfill"` would not.
5. **Verify every write by readback.** `set_values`, `set_active` and `copy_staging` read each value back; read their results, and report before/after values to the user.
6. **Staged values and inheritance.** A staged value (Active, Material, water conditions, loads, prestress, model boundaries) belongs to a phase. A null means it is not set there and PLAXIS uses the value of the phase's `PreviousPhase`; PLAXIS 3D often reads back the value that applies even when it is inherited. A phase created through these tools inherits its parent's state: change only what differs. `compare_phases` and `check_model(check="phase_chain")` show what actually changes.
7. **Phase list order is not construction order.** Rebuild the chain from each phase's `PreviousPhase`. A phase that starts from the wrong parent silently skips stages in the stress path.
8. **Long work runs as jobs.** `open_project`, `save_project`, `generate_mesh`, `calculate`, `copy_staging`, `compare_phases`, `check_model(check="phase_chain")`, `open_results`, `list_structures`, `export_results` and `export_plot` wait up to `wait_seconds` and then return a `job_id`. Follow it with `job_status(job_id, wait_seconds=...)` (max 50 s per call; `export_plot(job_id=...)` to get a plot's image). Never start the same write twice because a call returned before the job finished; check `job_status` first.
9. **3D is slow; plan for it.** Meshing a large model takes minutes, a phase can take an hour or more, Output loads a phase in 10-20 s on its first read, a plot export takes 10-30 s. Tell the user before starting long work, read only what the question needs, and prefer summaries and CSV exports.
10. **Stop means stop.** When the user says stop, call `cancel_job(job_id)` at once. For a calculation, the running phase finishes and no further phase starts; only Stop in the PLAXIS calculation window interrupts the running phase. Say so.
11. **Report failures by their message.** Quote PLAXIS's message and the phase's reached values (`calculation_log`, `list_steps`), never a bare code.
12. **Keep big results out of the chat.** A 3D wall has thousands of nodes. Export tables to CSV with `export_results` and report the file path plus the min/max (with location) the tool returns. Use `summary_only=true` on `get_results` when you only need extremes.
13. **Engineering judgement stays with the engineer.** Flag anything that looks wrong (parameters, factors, staging, water, boundaries); do not silently "fix" it. When details are missing (levels, parameters, sequence, factors), ask for them in one go instead of assuming "typical" values. If the user tells you to assume, state each assumption and repeat it in the final report.
14. **Empty is not a fact.** If a tool fails to connect or returns nothing unexpected, check `status` before drawing conclusions about the model.

## Paths and files

- Relative paths are inside the server's working directory (see `status`). Files are written only there or in the folder of a project opened through this server; other paths are refused with `PATH_REFUSED`.
- `export_results` writes into `folder` (default `exports`) under the working directory; `export_plot` writes PNGs into the exports folder unless `path` is given.
- A saved project is a small `.p3d` plus a `.p3dat` folder with the model data and results, which can be very large; saving to synced cloud folders can be slow.

## Workflow

### 1. Agree how to work

At the start of a modelling task, collect what it needs (from the open model, documents the user provides and the conversation) and ask for what is missing in one message. Then agree the way of working, unless the user already said:

- **Step by step**: do one stage of the work (e.g. soil and structures, materials, mesh, phases, water, design approach, calculation), report it, wait for the user's OK.
- **Build, review, then run**: do all the modelling, run the checks, report and stop; save and calculate only when told.
- **End to end**: build, check, save, calculate and report without stopping, except for decisions that cannot be undone or failures you cannot explain.

### 2. Understand a model

1. `status`, then `project_info(target="input")` (file, title, units, phases, mesh state with element and node counts).
2. `list_phases()`, then `read_values` on every phase for `Identification`, `PreviousPhase`, `DeformCalcType`, `PorePresCalcType`, `DesignApproach`, `ShouldCalculate`, `CalculationResult`, `Deform.UseDefaultIterationParams`. Build the phase tree from `PreviousPhase`.
3. `list_materials()`, then `read_values` on the soil sets (e.g. `SoilModel`, `DrainageType`, `gammaUnsat`, `gammaSat`, `ERef` (MC) or `E50Ref`/`EOedRef`/`EURRef` (HS), `nu`, `cRef`, `phi`, `psi`, `Rinter`, `K0Primary`) and the structural sets (`MaterialType`, `d`, `Gamma`, `E1`, `E2`, `StructNu12`, `G12`, `G13`, `G23`, `Isotropic` for plates; `A`, `E`, `I2`, `I3`, `Gamma` for beams; `EA` for anchors). Property names are matched whatever their case; use `list_members` on one object when unsure of a name.
4. `list_objects` for `plate`, `beam`, `embedded_beam`, `anchor`, `interface`, `surface_load`, `line_load`, `point_load` (use `compact=true` for long lists; page with `offset`/`limit`; `phase=...` adds the staged values), and `list_objects(kind="model_boundaries", phase=...)` for the fixities and flow boundaries of the model box.
5. `check_model(check="phase_chain")` for what changes in each phase and phases that look staged from the wrong parent; `check_model(check="design_approach")` if design approaches exist.

Summarise for the user: stratigraphy and materials, structures (with their position), construction sequence (as a tree), water approach, model boundaries, design approaches, accidental and safety phases, and anything inconsistent.

### 3. Change the model

- Plain properties (materials, phase settings): `set_values` without a phase. Staged values (Active, Material, water conditions, loads, prestress, `Deformations.BoundaryZMin` ...): `set_values` with `phase` per change or for the whole call.
- Activation: `set_active(objects, phases, active)`.
- New phases: `create_phase(reference_phase, position="after")` adds a child; `position="before"` inserts into the chain (the reference phase then starts from the new phase and needs recalculating). PLAXIS gives a new phase default calculation settings and no design approach: the reply lists `settings_not_copied` and a `design_approach_warning`; set what should carry over. Then set only what differs and confirm with `compare_phases(parent, new)`.
- Remove phases with `delete_phase(phase, reparent_children_to=<its PreviousPhase>)`. Moved phases and everything after them must be recalculated before their results are used.
- Make phases match another phase: `copy_staging(from_phase, to_phases, kinds, objects, dry_run=true)` first, show the change counts, then run it with `dry_run=false`.
- New soil, geometry, structures, loads, materials: `create(kind=...)` (see "Creating" below). Anything no tool covers: `run_command` (see `list_members` for an object's commands).
- After geometry changes, regenerate the mesh (`generate_mesh`) and re-find staged objects by position: their names may have changed.

Details: `references/staged-construction-and-water.md` and `references/modelling-practice.md`.

### 4. Check, save, calculate

1. Run the before-calculation checks (`references/checks.md`).
2. Save first (`save_project`), so a crash does not lose the setup.
3. Tell the user how long it may take (elements, phases), then `calculate(phases=[...])` (default: the phases marked `ShouldCalculate`). Phases run one at a time in chain order; with `parent_check="strict"` a phase whose parent has no valid results is skipped with a reason. Read the plan and any skipped phases in the first reply. Do not pass `parent_check="off"` without the user's agreement.
4. Follow with `job_status(job_id, wait_seconds=45)`. While a phase runs, report its live progress (step against max steps, SumMstage, error against tolerance) at sensible intervals, not on every poll.
5. When done, read each phase's state, log and reached values. A phase can be reported as calculated while SumMstage stayed below 1: the job lists it under `incomplete`; never call it OK without stating its SumMstage. The initial phase (K0 procedure) reports SumMstage 0: that is normal. A phase that stopped early with "Not enough load steps" (PLAXIS code 4, "failed soft") is `failed` with a `state_detail`; the steps it reached have results and `open_results` opens them with a warning. A phase PLAXIS refused to start is `failed` with `refused` and PLAXIS's reason (`plaxis_said`), even if an earlier run had calculated it. For failures use `calculation_log(phases="failed")` (it lists every phase without valid results: failed, refused and never calculated). Input keeps a failed or stopped phase's reached values from an earlier run (`may_be_stale`): for what it really reached, use the job's `final_progress` or Output's `list_steps`.
6. Save again to keep the results: PLAXIS Output reads only saved results.

### 5. Read results

1. `open_results(phase)` opens the project open in Input in Output and connects the output side; or `open_project(path, target="output")` opens any saved project in Output without touching Input.
2. A large model takes a while to load in Output; if Output tools report that it is still loading, wait and retry instead of reopening. Output keeps the results it loaded: recalculating in Input does not update them until they are opened again with `open_results`. Output tools add an `output_notice` when Output shows another project than Input, or when the project was saved in Input after Output opened it. Do not start a second `open_results` while one is running.
3. `list_steps(phases="all")` first: which phases have results and which stopped short.
4. `list_structures(names_only=true)` for Output's names (fast), then `list_structures(phase, kinds=[...])` for extent and shape of the ones you need (a job: a few seconds per structure on a big model). Output names whole structures and keeps names given in Input (e.g. `Dwallpanel1`).
5. Then `get_results`, `export_results`, `get_curve`, `export_plot`. Details and pitfalls: `references/results.md`.

### 6. Report

State what changed (before/after), which phases were calculated and how they ended (with reached SumMstage or SumMsf), file paths written, results as tables with units, phase names (identification and `Phase_n`) and locations [x, y, z], and every assumption or open question.

## Creating

`create(kind=..., ...)` switches PLAXIS to the right mode by itself and returns the created objects and the main one (`object`), renamed if `name` is given and with `material` assigned.

| kind | Built from | Example |
|---|---|---|
| `borehole` | `x`, `y` | `{"kind": "borehole", "x": 0, "y": 0}` |
| `soil_layer` | `top`/`bottom` levels (or `thickness`), at every borehole | `{"kind": "soil_layer", "top": 114, "bottom": 109.5}`, then `{"kind": "soil_layer", "bottom": 105.5}` for the next (a lower layer starts at the bottom of the one above: only the first layer's `top` can be set; a `bottom` at or above the current base is refused, while an explicit `thickness: 0` is allowed); then set `Soillayer_1.Soil` `Material` (layer and borehole members are reachable in soil mode only) |
| `model_extent` | `points` [[xmin, ymin], [xmax, ymax]] | `{"kind": "model_extent", "points": [[0, 0], [100, 100]]}`; the depth follows the layers |
| `water_level` | `points` (3+ [x, y, z]) | `{"kind": "water_level", "points": [[0, 0, 107], [12.5, 0, 107], [12.5, 12.5, 107], [0, 12.5, 107]]}`; use it in a phase on a soil's water conditions: `Conditions` `"customlevel"`, `Level` `{"ref": "UserWaterLevel_1"}` |
| `point`, `line`, `surface` | `points` [[x, y, z], ...] (surface: 3+) | `{"kind": "surface", "points": [[0,-5,0],[0,5,0],[0,5,-8],[0,-5,-8]]}` |
| `extrusion` | `on` (surfaces/lines), `vector` [dx, dy, dz] | `{"kind": "extrusion", "on": ["Polygon_2"], "vector": [0, 0, -3]}` |
| `plate`, `geogrid`, `interface` (`side`), `surface_load`, `surface_displacement`, `contraction`, `flow_bc`, `surface_drain` | `on` (surfaces) or `points` (3+) | `{"kind": "plate", "points": [...4 corners...], "name": "Wall_N", "material": "DWall"}` |
| `beam`, `embedded_beam`, `anchor`, `cable`, `line_load`, `line_displacement`, `line_drain`, `well` | `on` (lines) or `points` (2+) | `{"kind": "anchor", "points": [[0,-14,-3],[0,14,-3]], "material": "Strut S1"}` |
| `fixed_end_anchor`, `point_load`, `point_displacement` | `on` (points) or `points` | `{"kind": "point_load", "points": [[5, 0, 0]]}` |
| `material` | `material_type` (soil, plate, beam, embedded_beam, anchor, geogrid, cable), `properties` | see below |

- Structural materials in PLAXIS 3D have no stiffness properties until `MaterialType` is set; `create` sets `"Elastic"` first unless given, and `"CrossSectionType": "userdefined"` for beams given `A`/`I2`/`I3`. Plate: `{"Identification": "1.0 m D-wall", "d": 1.0, "Gamma": 5, "E1": 3e7, "StructNu12": 0.2}` (isotropic by default; for anisotropic set `"Isotropic": false` with `E2`, `G12`, `G13`, `G23`). Beam: `{"Identification": "Waler", "A": 0.01, "E": 2.1e8, "Gamma": 78.5, "I2": 1e-4, "I3": 2e-4}`. Soil: `{"Identification": "Sand", "SoilModel": "mohrcoulomb", "gammaUnsat": 18, "gammaSat": 20, "ERef": 30000, "nu": 0.3, "cRef": 1, "phi": 30}`. `K0nc` of Hardening Soil is derived by PLAXIS (read-only): do not give it. `Rinter` needs `InterfaceStrengthDetermination` "Manual" (`create` sets it when `Rinter` is given). Hardening Soil uses `nuUR` (not `nu`) and `E50Ref`, `EOedRef`, `EURRef`. For steady-state flow give non-zero `PermHorizontalPrimary`, `PermHorizontalSecondary` and `PermVertical`. Giving `K0Primary`/`K0Secondary` sets `K0Determination` "Manual" (and `K0PrimaryIsK0Secondary` false for `K0Secondary`) first; given only `K0Secondary`, `K0Primary` is set from Jaky (1 - sin φ, needs `phi`) and `k0_note` says so. Hardening Soil: PLAXIS rejects some E50ref/Eoedref/Eurref, φ and K0nc combinations as an "Invalid material" when calculating; `calculate` then reports the phases `refused` with PLAXIS's reason.
- Always give a material an `Identification`: a `<NoName>` one is hard to tell apart, and PLAXIS can refuse to calculate with it. PLAXIS 3D names a material after its Identification ("Fill MC" -> `FillMC`): use the name `create` returns (`name_note`), and after changing an Identification with `set_values` use `renamed_to`.
- A name must be unique across all objects, materials included (`rename_error` otherwise).
- The model extent: `create(kind="model_extent", points=[[xmin, ymin], [xmax, ymax]])`.

## Saving

- `save_project()` saves in place; `save_project(path="name.p3d")` saves a copy (inside the working directory or the project's folder). Only save in place when the user asked for it.
- The tool checks the file was really written. If Output has the same project open as a project (`open_project(target="output")`), `save_project` refuses with `SAVE_BLOCKED` before PLAXIS can stop on a modal "Save failure" dialog: `close_project(target="output")` first. PLAXIS Output holding the result files open can also make a save incomplete (`SAVE_INCOMPLETE`): then `close_project(target="output")`, save again, and reopen the results afterwards if still needed.
- `close_project(target="input")` and `new_project` discard unsaved changes: save first or confirm with the user.
- A project's files are the `.p3d` and the `.p3dat` folder beside it. If they were deleted while the project is open, PLAXIS can neither save it nor a copy (`PROJECT_FILES_MISSING`): open an existing project instead.
- After a crash, `recover_project` loads PLAXIS's automatic recovery copy.

## Tool guide

| Area | Tools | Notes |
|---|---|---|
| Connection | `status`, `connect(target)`, `disconnect(target)` | `target`: `"both"`, `"input"`, `"output"`. Connect explicitly only to test the setup or after restarting PLAXIS. |
| Project | `project_info(target)`, `open_project(path, target, wait_seconds)`, `save_project(path, wait_seconds)`, `close_project(target)`, `new_project()`, `recover_project()` | `open_project` in Input to model, in Output to read results. |
| Read model | `list_phases(target)`, `list_materials(target)`, `list_objects(kind, target, phase, x_range, y_range, z_range, mode, offset, limit, compact)`, `inspect(path, target, limit)`, `list_members(path, target)`, `read_values(paths, properties, phases, inherited, target)` | `list_objects` kinds: point, line, polycurve, surface, volume, borehole, soil_layer, tunnel, soil, plate, beam, embedded_beam, anchor, cable, geogrid, interface, surface_load, line_load, point_load, surface/line/point_displacement, contraction, volume_strain, flow_bc, well, drain, water_level, water_conditions, model_boundaries, model_water. `mode`: `"inside"` (default) or `"intersects"`. Batch reads with `read_values` instead of many `inspect` calls; with `phases` it gives the value that applies in each phase (`inherited_from` says where it was set; `inherited=false` for only what each phase sets). PLAXIS 3D Input has phases only in the mesh, flow conditions and staged construction modes: tools that need phases switch to staged construction. |
| Edit model | `set_values(changes, phase)`, `set_active(objects, phases, active)`, `create(kind, points, on, x, y, thickness, top, bottom, vector, side, material_type, name, material, properties)`, `set_mode(mode, phase)`, `run_command(command, path, arguments, target)` | `set_values` reports failures per change; the rest still applies. A parent object cut into pieces (`WallX` -> `WallX_1`...; interfaces too) works in `set_active` and staged `set_values`: every piece is changed. Modes: soil, structures, mesh, flow_conditions, staged_construction (tools switch mode by themselves). |
| Phases | `create_phase(reference_phase, position, identification)`, `delete_phase(phase, reparent_children_to)`, `copy_staging(from_phase, to_phases, kinds, objects, dry_run, fill_inherited, wait_seconds)`, `compare_phases(phase_a, phase_b, kinds, objects, wait_seconds)` | Kinds for copy/compare: soil, water_conditions, model_boundaries, model_water, flow_bc, interface, surface_load, line_load, point_load, surface/line/point_displacement, plate, beam, embedded_beam, anchor, cable, geogrid, contraction, volume_strain, well, drain. |
| Tunnels | `describe_tunnels(names, phases, staged)`, `create_tunnel(shape, origin/centre, direction, length/trajectory, lining, face_load, volumes, slicing, excavation_method, generate)`, `generate_tunnel(names, regenerate_phases)`, `stage_tunnel(tunnel, phase, excavate, excavate_from, install, lining, contraction, face_pressure, dry)` | A circular tunnel's origin is its invert. Generate after any change, then mesh. Stage by slice number from `describe_tunnels(staged=true)`; a negative face pressure pushes the face forward along the trajectory. Lining results: the slice's `output_plates` in `get_results`. |
| Mesh and calculation | `generate_mesh(element_size_factor, enhanced_refinement, settings, wait_seconds)`, `calculate(phases, parent_check, wait_seconds)`, `calculation_log(phases)` | Mesh `settings`: `Coarseness` (0.1 very coarse, 0.075 coarse, 0.05 medium = default, 0.035 fine, 0.025 very fine), `UseEnhancedRefinements`, `EMRGlobalScale`, `EMRMinElementSize`, `UseSweptMeshing`; the current ones are in `project_info` (mesh.settings) or `read_values(paths=["Model.MeshOptions"], ...)`. A refused run (PLAXIS names the reason, e.g. an invalid material) is reported `failed` with `refused`. `calculation_log` takes `"failed"`, `"all"` or a list. |
| Checks | `check_model(check, phases, kinds, max_differences, wait_seconds)`, `factor_links(design_approach, set)` | `check`: `"phase_chain"` (a job, slow on big models; pass a list of phases when only some changed) or `"design_approach"`. |
| Results | `open_results(phase, wait_seconds)`, `list_result_types(group, contains)`, `get_results(result_types, phase, phases, objects, step, location, at, along, points, offset, limit, summary_only)`, `list_steps(phase, phases, offset, limit)`, `get_curve(x, y, phases, point, coords, max_points)`, `list_structures(phase, kinds, names_only)`, `export_results(kind, phases, folder, objects, result_types, quantities, combined, prefix, overwrite, wait_seconds)` | One result group per `get_results` call. Do not guess result type names: use `list_result_types`. The whole soil body is refused: give `objects` (soil clusters), `at` or `along`. |
| Plots | `list_plots()`, `create_plot(kind, objects, start, end, through, base_plot)`, `export_plot(plot, phase, step, result_type, plot_type, scale_factor, view, zoom, hide, show, frame, width, height, path, overwrite, return_image, job_id)` | A plot keeps the kind of results it was created with; use `create_plot(kind="structure")` for plate and beam diagrams. Scripting cannot close plots. |
| Jobs | `job_status(job_id, target, wait_seconds)`, `cancel_job(job_id)` | `job_status()` without an id lists recent jobs. |

## Example calls

Find the soil volumes of one excavation stage inside a shaft (by position, with their staged values):
```json
list_objects {"kind": "soil", "x_range": [-14, 14], "y_range": [-14, 14], "z_range": [-8.5, -1.55],
              "mode": "inside", "phase": "Phase_6", "compact": true}
```

Excavate them and make their water dry (soil `Soil_i_..._j` has water conditions with every `Soil_` replaced by `WaterConditions_`):
```json
set_values {"phase": "Phase_7", "changes": [
  {"path": "Soil_1_Soil_5_1", "property": "Active", "value": false},
  {"path": "WaterConditions_1_WaterConditions_5_1", "property": "Conditions", "value": "Dry"}]}
```

Model boundaries and global water level in a phase:
```json
read_values {"paths": ["Deformations", "GroundwaterFlow", "Water"],
             "properties": ["BoundaryZMin", "BoundaryXMin", "GlobalWaterLevel"], "phases": ["Phase_7"]}
```

Own numerical settings for one phase (defaults must be switched off first, in the same list):
```json
set_values {"changes": [
  {"path": "Phase_9", "property": "Deform.UseDefaultIterationParams", "value": false},
  {"path": "Phase_9", "property": "Deform.MaxSteps", "value": 2000}]}
```

Mesh with enhanced refinement and a finer global size:
```json
generate_mesh {"element_size_factor": 0.07, "settings": {"UseEnhancedRefinements": true, "EMRGlobalScale": 1.2}}
```

Plate forces of one wall panel over several phases (envelope with phase and location of each extreme):
```json
list_structures {"names_only": true}
get_results {"result_types": ["Plate.N11", "Plate.M11", "Plate.Q13"], "phases": ["Phase_4", "Phase_6", "Phase_8"],
             "objects": ["Dwallpanel1"]}
```

Settlement along a line at the ground surface:
```json
get_results {"result_types": ["Soil.Uz"], "phase": "Phase_8", "along": [[-60, 0, 0], [60, 0, 0]], "points": 61}
```

Export structure tables (forces and displacements, one combined file per quantity and type, with envelope):
```json
export_results {"kind": "structures", "phases": "all", "objects": ["Dwallpanel1", "Dwallpanel2"],
                "quantities": ["forces", "displacements"], "combined": true, "prefix": "walls"}
```

Export a bending moment plot of one wall:
```json
create_plot {"kind": "structure", "objects": ["Dwallpanel1"]}
export_plot {"plot": "<plot name from the reply>", "phase": "Phase_8", "result_type": "Plate.M11",
             "view": "front", "zoom": {"object": "Dwallpanel1"}}
```

## Key PLAXIS 3D facts

- **Write enums as text**: `PorePresCalcType` `"Phreatic"`, `"Use pressures from previous phase"`, `"Steady state groundwater flow"`; `DeformCalcType` e.g. `"Plastic"`, `"Safety"`, `"Consolidation"`; water conditions `"Dry"`, `"Head"`, `"Global level"`; model boundaries `Deformations.Boundary*` `"free"`, `"normallyfixed"`, `"horizontallyfixed"`, `"verticallyfixed"`, `"fullyfixed"` and `GroundwaterFlow.Boundary*` `"open"`, `"closed"`. Reads may return codes or lower-case text; compare with a phase whose setting you know.
- **Setting a water condition's `Conditions` can change its `Active`** in that phase (PLAXIS does this itself). Read `Active` back after setting water conditions.
- **A phase on "Use pressures from previous phase" ignores its own water conditions and flow boundaries**; differences there are not errors.
- **`Deform.UseDefaultIterationParams` must be false** before `Deform.MaxSteps`, `Deform.ToleratedError`, `Deform.MaxIterations`, `Deform.ArcLengthControl` and similar can be set. Put both changes in one `set_values` list.
- **Editing a phase does not change later phases that have their own (explicit) value**; only inherited values follow. After an edit, check the later phases (`compare_phases`, `check_model(check="phase_chain")`) and set or copy the value where it must hold.
- **PLAXIS cannot report design approach material links.** `factor_links` shows only links made through this server; an empty list does not prove there are none. Confirm others in PLAXIS's Design approaches window.
- **Output names whole structures** with Input's names; phases without results are refused rather than read as zeros; only stored steps have results.
- **Plate results are per unit width in the plate's local axes** (N11, N22, Q12, Q13, Q23, M11, M22, M12): which local direction is vertical depends on how the surface was drawn. Check on one plate before comparing walls (see `references/results.md`).
- **Staged edits to a calculated phase** (`set_values` with a phase, `set_active`) do not mark it for recalculation either: the reply's `recalculate_note` names such phases; calculate them by name.
- **Soil-mode changes after calculating** (e.g. a borehole's `Head`, layer levels) do not mark the phases for recalculation in PLAXIS: they still show `calculated` with results from before. Recalculate the affected phases yourself (`calculate` with their names).
- **Face views of a plate:** the default plot type for plate displacements draws the deformed plate, which looks like a flat panel seen face-on; use `plot_type: "shadings"` (contours) for a face view.
- **Zoom is loose in 3D.** PLAXIS frames a `zoom` box or object with a wide margin, so a small structure in a big model may still look small: use a `view` that looks at its face, hide surrounding objects (`hide`), or crop the image afterwards.
- **Plots keep their kind.** A structure plot (`create_plot(kind="structure")`) takes structure results; Output's model plot (Plot_1) takes soil results. Plots created after Output has shown structure results (cross-sections included) may only take structure results; if PLAXIS says a plot "requires 'Plate'" for soil results, use Plot_1, or open the results again (`open_results`) and make the cross-section first. `view` sets the camera (`"top"`, `"front"`, `"back"`, `"left"`, `"right"`, `"bottom"`, `"default"` or a viewpoint [x, y, z]) and is not put back; `zoom` takes `"full"`, an object name, `{"box": [[x1, y1, z1], [x2, y2, z2]]}` or `{"point": [x, y, z]}`.
- **Output reads saved results**: save after calculating, before `open_results`.

## When something goes wrong

- Connection fails: `status` explains why (program not running, scripting server off, wrong port or password, a dialog open in PLAXIS). Ask the user to fix it in PLAXIS (e.g. enable the remote scripting server, answer the dialog), then `connect`. Do not loop retries.
- A project saved by a newer PLAXIS version cannot be opened by an older Input or Output: tell the user.
- A tool reports a dialog open in PLAXIS: quote it and ask the user to answer it in PLAXIS.
- A calculation is refused before it starts (e.g. "features of type Beam with no material"): quote PLAXIS's message, fix the model with the user's agreement, then calculate again.
- A job failed: its error is returned as a tool error with the job id; read the message, check the model state (e.g. `compare_phases` after a copy) before trying again.
