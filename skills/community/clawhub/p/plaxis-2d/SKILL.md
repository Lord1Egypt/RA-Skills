---
name: plaxis-2d
description: Build, inspect, change, calculate and read results of PLAXIS 2D models through the plaxis-2d MCP tools, which drive both PLAXIS Input and PLAXIS Output. Covers geotechnical FE work - geometry, materials, meshing, staged construction and phase inheritance, groundwater (phreatic, steady-state flow, water conditions), deep excavations and retaining walls with struts or anchors, bored tunnels (lining, contraction/volume loss, grout pressure, settlement troughs), Eurocode 7 design approaches (DA1 C1/C2, partial factors, material links, load factor labels), strut failure cases, safety phases, and results such as wall forces, envelopes, displacements, strut forces, CSV exports and plots. Use whenever the user mentions PLAXIS, a .p2dx project, phases, excavation stages, struts, anchors, tunnels, wall forces or deflections, lining forces, settlements, design approaches or factor of safety.
---

> PLAXIS is a trademark of its owner. This skill and the plaxis-2d server are unofficial.

# PLAXIS 2D

You drive a live PLAXIS 2D session through one MCP server, `plaxis-2d`. It talks to two programs:

- **PLAXIS Input**: the model (geometry, materials, mesh, phases) and the calculation.
- **PLAXIS Output**: the results of a saved, calculated project.

Tools that exist on both sides take `target="input"` or `target="output"`. The server connects by itself on first use; `status` shows both sides, the working directory and any running job.

## Reference files (read when the task needs them)

- `references/staged-construction-and-water.md`: read before creating, editing or reviewing phases, activation, water levels, flow boundaries or pore pressure settings.
- `references/modelling-practice.md`: read before building or reviewing a model (geometry, materials, walls, struts, anchors, interfaces, loads, mesh, numerical control).
- `references/design-approaches.md`: read before setting up or checking Eurocode 7 design approaches, accidental (strut failure) cases or safety phases.
- `references/tunnels.md`: read before building, staging or reviewing a tunnel (lining, contraction, grout pressure) or reading lining forces and settlement troughs.
- `references/results.md`: read before extracting, exporting, combining or plotting results in Output.
- `references/checks.md`: read before calculating, and before reporting results as final.

## Golden rules

1. **Work on a copy and never overwrite without being asked.** Before the first edit, confirm with the user that the open project is a working copy, or save a copy first with `save_project(path=...)` under a new name. Do not save in place, calculate, delete phases or start a new project unless the user asked for it. Tools marked destructive (`new_project`, `close_project`, `delete_phase`, `run_command`) can lose work.
2. **Read before you write.** Understand the model first (see "Understand a model"). Never guess object names: PLAXIS numbers them (`Soil_5_12`, `NodeToNodeAnchor_4_1`, `Plate_1_3`) and the numbers change when geometry or the mesh is regenerated. Find objects by geometry (`list_objects` with `x_range`/`y_range`) rather than by names you remember.
3. **Objects are passed as `{"ref": "<name>"}`.** A bare string is sent as text. `{"value": {"ref": "Backfill"}}` assigns a material; `"Backfill"` would not.
4. **Verify every write by readback.** `set_values`, `set_active` and `copy_staging` read each value back; read their results, and report before/after values to the user. A write PLAXIS "accepts" can read back differently.
5. **A null staged value means inherited.** It is not set in that phase; PLAXIS uses the value from the phase's `PreviousPhase` (and so on up the chain). Nulls are normal and are not errors. A phase created through these tools starts with everything null, so it calculates with its parent's state: change only what differs. Phases created in PLAXIS's own window usually hold explicit values for everything, so reads there show few or no nulls. Calculating also leaves explicit values in the calculated phases (seen in PLAXIS 2025): after a calculation, a change to an early phase no longer flows on to later phases by itself, so check and set those too; `compare_phases` and `check_model(check="phase_chain")` show what actually changes either way.
6. **Phase list order is not construction order.** Rebuild the chain from each phase's `PreviousPhase`. A phase that starts from the wrong parent silently skips stages in the stress path.
7. **Long work runs as jobs.** `open_project`, `save_project`, `generate_mesh`, `calculate`, `copy_staging`, `compare_phases`, `check_model(check="phase_chain")`, `open_results` and `export_results` wait up to `wait_seconds` and then return a `job_id`. Follow it with `job_status(job_id, wait_seconds=...)` (max 50 s per call). Never start the same write twice because a call returned before the job finished; check `job_status` first.
8. **Stop means stop.** When the user says stop, call `cancel_job(job_id)` at once. For a calculation, the running phase finishes and no further phase starts; only Stop in the PLAXIS calculation window interrupts the running phase. Say so.
9. **Report failures by their message.** Quote PLAXIS's message and the phase's reached values (`calculation_log`, `list_steps`), never a bare code.
10. **Keep big results out of the chat.** Export tables to CSV with `export_results` and report the file path plus the min/max the tool returns. Use `summary_only=true` on `get_results` when you only need extremes.
11. **Engineering judgement stays with the engineer.** Flag anything that looks wrong (parameters, factors, staging, water); do not silently "fix" it. When details are missing (levels, parameters, sequence, factors), ask for them in one go instead of assuming "typical" values. If the user tells you to assume, state each assumption and repeat it in the final report.
12. **Empty is not a fact.** If a tool fails to connect or returns nothing unexpected, check `status` before drawing conclusions about the model.

## Paths and files

- Relative paths are inside the server's working directory (see `status`). Files are written only there or in the folder of a project opened through this server; other paths are refused with `PATH_REFUSED`.
- `export_results` writes into `folder` (default `exports`) under the working directory; `export_plot` writes PNGs into the exports folder unless `path` is given.
- A saved project is a small `.p2dx` plus a `.p2dxdat` folder with the model data and results, which can be large; saving to synced cloud folders can be slow.

## Workflow

### 1. Agree how to work

At the start of a modelling task, collect what it needs (from the open model, documents the user provides and the conversation) and ask for what is missing in one message. Then agree the way of working, unless the user already said:

- **Step by step**: do one stage of the work (e.g. geometry and mesh, materials, phases, water, design approach, calculation), report it, wait for the user's OK.
- **Build, review, then run**: do all the modelling, run the checks, report and stop; save and calculate only when told.
- **End to end**: build, check, save, calculate and report without stopping, except for decisions that cannot be undone or failures you cannot explain.

### 2. Understand a model

1. `status`, then `project_info(target="input")` (file, title, units, phases, mesh state).
2. `list_phases()`, then `read_values` on every phase for `Identification`, `PreviousPhase`, `DeformCalcType`, `PorePresCalcType`, `DesignApproach`, `ShouldCalculate`, `CalculationResult`, `Deform.UseDefaultIterationParams`. Build the phase tree from `PreviousPhase`.
3. `list_materials()`, then `read_values` on the soil sets (e.g. `SoilModel`, `DrainageType`, `gammaUnsat`, `gammaSat`, `ERef`/`E50Ref`, `nu`, `cRef`, `phi`, `psi`, `Rinter`, `K0Primary`) and the structural sets (`EA1`, `EI`, `w`, `d` for plates; `EA`, `LSpacing` for anchors). Use `list_members` on one object when unsure of a property name.
4. `list_objects` for `plate`, `anchor`, `embedded_beam`, `interface`, `line_load`, `point_load` (use `compact=true` for long lists; page with `offset`/`limit`), then `read_values(..., properties=["Active"], phases=[...])` for the activation table.
5. `check_model(check="phase_chain")` for what changes in each phase and phases that look staged from the wrong parent; `check_model(check="design_approach")` if design approaches exist.

Summarise for the user: stratigraphy and materials, structures, construction sequence (as a tree), water approach, design approaches, accidental and safety phases, and anything inconsistent.

### 3. Change the model

- Plain properties (materials, phase settings): `set_values` without a phase. Staged values (Active, Material, water conditions, loads, prestress): `set_values` with `phase` per change or for the whole call.
- Activation: `set_active(objects, phases, active)`. Prefer the features' own names (`Plate_1`, `PositiveInterface_1`, `NegativeInterface_1`, `LineLoad_1`, `FixedEndAnchor_1`). In staged construction a feature is split into pieces (`FixedEndAnchor_1_1`, `Plate_1_1`, `Plate_1_2` ...) that hold the staged values; `set_values` with a feature's own name writes to all its pieces and lists them in `applied_to`. On a geometric line or polygon it switches every feature on it, including groundwater flow boundaries on that line (seepage by default) and the interfaces' flow settings; check `list_objects(kind="flow_bc", phase=...)` afterwards, or activate the plate and interfaces themselves.
- New phases: `create_phase(reference_phase, position="after")` adds a child; `position="before"` inserts into the chain (the reference phase then starts from the new phase and needs recalculating). PLAXIS gives a new phase default calculation settings and no design approach: the reply lists `settings_not_copied` and a `design_approach_warning`; set what should carry over. Then set only what differs and confirm with `compare_phases(parent, new)`.
- Remove phases with `delete_phase(phase, reparent_children_to=<its PreviousPhase>)`. Moved phases and everything after them must be recalculated before their results are used.
- Make phases match another phase: `copy_staging(from_phase, to_phases, kinds, objects, dry_run=true)` first, show the change counts, then run it with `dry_run=false`.
- New geometry, structures, loads, materials: `create(kind=...)`. Anything no tool covers: `run_command` (see `list_members` for an object's commands).
- After geometry changes, regenerate the mesh (`generate_mesh`) and re-find soil clusters by geometry: their names may have changed.

Details: `references/staged-construction-and-water.md` and `references/modelling-practice.md`.

### 4. Check, save, calculate

1. Run the before-calculation checks (`references/checks.md`).
2. Save first (`save_project`), so a crash does not lose the setup.
3. `calculate(phases=[...])` (default: the phases marked `ShouldCalculate`). Phases run one at a time in chain order; with `parent_check="strict"` a phase whose parent has no valid results is skipped with a reason. Read the plan and any skipped phases in the first reply. Do not pass `parent_check="off"` without the user's agreement.
4. Follow with `job_status(job_id, wait_seconds=45)`. While a phase runs, report its live progress (step against max steps, SumMstage, error against tolerance) at sensible intervals, not on every poll.
5. When done, read each phase's state, log and reached values. A phase can be reported as calculated while SumMstage stayed below 1: the job lists it under `incomplete`; never call it OK without stating its SumMstage. A K0-procedure initial phase reports SumMstage 0; that is normal and not listed as incomplete. For failures use `calculation_log(phases="failed")`. Input keeps a failed or stopped phase's reached values from an earlier run (`may_be_stale`): for what it really reached, use the job's `final_progress` or Output's `list_steps`.
6. Save again to keep the results: PLAXIS Output reads only saved results.

### 5. Read results

1. `open_results(phase)` opens the project open in Input in Output and connects the output side; or `open_project(path, target="output")` opens any saved project in Output without touching Input.
2. A large model can take a minute or two to load in Output after `open_results`; if Output tools report that it is still loading, wait and retry instead of reopening. Output keeps the results it loaded. Changing or saving the model in Input does not change them; recalculating does, and then Output shows the old results until they are opened again with `open_results`. Output tools add an `output_notice` when Output shows another project than Input, or when the project was saved in Input after Output opened it; PLAXIS itself refuses with `OUTPUT_STALE` only when the loaded phases or steps no longer exist. `open_results` needs the project saved in a file that still exists. When Output is starting, its first view can time out; `open_results` then tries once more by itself (its reply notes it). If it still reports a dialog or times out, ask the user to look at PLAXIS Input and Output (a message may be waiting) before trying again, and do not start a second `open_results` while one is running.
3. `list_steps(phases="all")` first: which phases have results and which stopped short.
4. `list_structures(phase)` to get Output's names for walls, struts and other structures (Output names whole structures: Input's `Plate_1_1`, `Plate_1_2` ... are Output's `Plate_1`).
5. Then `get_results`, `export_results`, `get_curve`, `export_plot`. Details and pitfalls: `references/results.md`.

### 6. Report

State what changed (before/after), which phases were calculated and how they ended (with reached SumMstage or SumMsf), file paths written, results as tables with units and phase names (identification and `Phase_n`), and every assumption or open question.

## Saving

- `save_project()` saves in place; `save_project(path="name.p2dx")` saves a copy (inside the working directory or the project's folder). Only save in place when the user asked for it.
- Finish every Output job (exports, plots) before saving, opening or closing a project in Input: a save while Output works on the project stops Output on a dialog no tool can close. The server refuses with `OUTPUT_BUSY` while an Output job or call (such as `export_plot`) runs; wait for it (`job_status`) or cancel it, then try again.
- The tool checks the file was really written. PLAXIS Output holding the result files open can make a save incomplete (`SAVE_INCOMPLETE`): then `close_project(target="output")`, save again, and reopen the results afterwards if still needed.
- `close_project(target="input")` and `new_project` discard unsaved changes: save first or confirm with the user.
- A project's files are the `.p2dx` and the `.p2dxdat` folder beside it. If they were deleted while the project is open, PLAXIS can neither save it nor a copy (`PROJECT_FILES_MISSING`): open an existing project instead.
- After a crash, `recover_project` loads PLAXIS's automatic recovery copy.

## Tool guide

| Area | Tools | Notes |
|---|---|---|
| Connection | `status`, `connect(target)`, `disconnect(target)` | `target`: `"both"`, `"input"`, `"output"`. Connect explicitly only to test the setup or after restarting PLAXIS. |
| Project | `project_info(target)`, `open_project(path, target, wait_seconds)`, `save_project(path, wait_seconds)`, `close_project(target)`, `new_project(extents)`, `recover_project()` | `open_project` in Input to model, in Output to read results. |
| Read model | `list_phases(target)`, `list_materials(target)`, `list_objects(kind, target, phase, x_range, y_range, mode, offset, limit, compact)`, `inspect(path, target, limit)`, `list_members(path, target)`, `read_values(paths, properties, phases, target)` | `list_objects` kinds: point, line, polygon, borehole, soil_layer, soil, plate, geogrid, anchor, embedded_beam, interface, line_load, point_load, flow_bc, line_displacement, line_contraction, water_level, water_conditions. Pass `phase` to get staged values. Batch reads with `read_values` instead of many `inspect` calls. |
| Edit model | `set_values(changes, phase)`, `set_active(objects, phases, active)`, `create(kind, points, on, x, thickness, side, material_type, name, material, properties)`, `set_mode(mode, phase)`, `run_command(command, path, arguments, target)` | `set_values` reports failures per change; the rest still applies. Modes: soil, structures, mesh, flow_conditions, staged_construction (tools switch mode by themselves). |
| Tunnels | `create_tunnel(center, radius, shape, lining, material, name, cross_section)`, `list_tunnels()` | See `references/tunnels.md`. |
| Phases | `create_phase(reference_phase, position, identification)`, `delete_phase(phase, reparent_children_to)`, `copy_staging(from_phase, to_phases, kinds, objects, dry_run, fill_inherited, wait_seconds)`, `compare_phases(phase_a, phase_b, kinds, objects, wait_seconds)` | Kinds for copy/compare/chain: soil, global_water (the phase's global water level), flow_model_bc and deformation_bc (model boundaries of GroundwaterFlow and Deformations), water_conditions, flow_bc, interface, line_load, point_load, line_displacement, plate, line_contraction, anchor, embedded_beam, geogrid. |
| Mesh and calculation | `generate_mesh(element_size_factor, enhanced_refinement, wait_seconds)`, `calculate(phases, parent_check, wait_seconds)`, `calculation_log(phases)` | `calculation_log` takes `"failed"`, `"all"` or a list. |
| Checks | `check_model(check, phases, kinds, max_differences, wait_seconds)`, `factor_links(design_approach, set)` | `check`: `"phase_chain"` (a job, slow on big models; pass a list of phases when only some changed) or `"design_approach"`. |
| Results | `open_results(phase, wait_seconds)`, `list_result_types(group, contains)`, `get_results(result_types, phase, phases, objects, step, location, at, along, points, offset, limit, summary_only)`, `list_steps(phase, phases, offset, limit)`, `get_curve(x, y, phases, point, coords, max_points)`, `list_structures(phase, kinds)`, `export_results(kind, phases, folder, objects, result_types, quantities, combined, prefix, overwrite, wait_seconds)` | One result group per `get_results` call. Do not guess result type names: use `list_result_types`. |
| Plots | `list_plots()`, `create_plot(kind, objects, start, end, base_plot)`, `export_plot(plot, phase, step, result_type, plot_type, scale_factor, zoom, hide, show, frame, width, height, path, overwrite, return_image)` | A plot keeps the kind of results it was created with; use `create_plot(kind="structure")` for wall diagrams. Scripting cannot close plots. |
| Jobs | `job_status(job_id, target, wait_seconds)`, `cancel_job(job_id)` | `job_status()` without an id lists recent jobs. |

## Example calls

Read staged values of struts in several phases (null = inherited):
```json
read_values {"paths": ["NodeToNodeAnchor_1_1", "NodeToNodeAnchor_2_1"],
             "properties": ["Active", "Material", "AdjustPrestress", "PrestressForce"],
             "phases": ["Phase_3", "Phase_4", "Phase_5"]}
```

Set staged values (deactivate excavated soil, make its water Dry, prestress a strut):
```json
set_values {"changes": [
  {"path": "Soil_4_2", "property": "Active", "value": false, "phase": "Phase_6"},
  {"path": "WaterConditions_4_2", "property": "Conditions", "value": "Dry", "phase": "Phase_6"},
  {"path": "NodeToNodeAnchor_2_1", "property": "AdjustPrestress", "value": true, "phase": "Phase_7"},
  {"path": "NodeToNodeAnchor_2_1", "property": "PrestressForce", "value": -300, "phase": "Phase_7"}]}
```

Own numerical settings for one phase (defaults must be switched off first, in the same list):
```json
set_values {"changes": [
  {"path": "Phase_9", "property": "Deform.UseDefaultIterationParams", "value": false},
  {"path": "Phase_9", "property": "Deform.MaxSteps", "value": 2000}]}
```

Copy staging from one phase to others, dry run first:
```json
copy_staging {"from_phase": "Phase_8", "to_phases": ["Phase_12"], "kinds": ["soil", "water_conditions"], "dry_run": true}
```

Calculate and follow the job:
```json
calculate {"phases": ["Phase_6", "Phase_7", "Phase_8"], "wait_seconds": 20}
job_status {"job_id": "<job_id from the reply>", "wait_seconds": 45}
```

Open results and get the wall force envelope over several phases:
```json
open_results {"phase": "Phase_8"}
list_structures {"phase": "Phase_8", "kinds": ["plate"]}
get_results {"result_types": ["Plate.Nx2D", "Plate.Q2D", "Plate.M2D"], "phases": ["Phase_4", "Phase_6", "Phase_8"], "objects": ["Plate_1"]}
```

Export structure tables (forces and displacements, one combined file per quantity, with envelope):
```json
export_results {"kind": "structures", "phases": "all", "objects": ["Plate_1", "Plate_2"],
                "quantities": ["forces", "displacements"], "combined": true, "prefix": "walls"}
```

Export a bending moment plot of one wall:
```json
create_plot {"kind": "structure", "objects": ["Plate_1"]}
export_plot {"plot": "<plot name from the reply>", "phase": "Phase_8", "result_type": "Plate.M2D",
             "zoom": {"object": "Plate_1"}, "width": 1600, "height": 1000}
```

Check design approaches and link soil strength parameters to a factor label (dry run first):
```json
check_model {"check": "design_approach"}
factor_links {"design_approach": "DesignApproach_2",
              "set": {"label": "MaterialFactorLabel_2", "materials": "all_soils", "parameters": ["cRef", "phi"], "dry_run": true}}
```

## Key PLAXIS facts

- **Write enums as text**: `PorePresCalcType` `"Phreatic"`, `"Use pressures from previous phase"`, `"Steady state groundwater flow"`; `DeformCalcType` e.g. `"Plastic"`, `"Safety"`, `"Consolidation"`; water conditions `"Dry"`, `"Head"`, `"Global level"`; flow boundaries `"Head"`, `"Closed"`, `"Seepage"`, and their `Distribution` `"Uniform"` or `"Start/end values"` (a head that changes along a segment always uses start/end values: see `references/staged-construction-and-water.md`). Reads may return codes; do not rely on remembered code numbers, compare with a phase whose setting you know.
- **Setting a water condition's `Conditions` can change its `Active`** in that phase (PLAXIS does this itself). Read `Active` back after setting water conditions.
- **A phase on "Use pressures from previous phase" ignores its own water conditions and flow boundaries**; differences there are not errors.
- **`Deform.UseDefaultIterationParams` must be false** before `Deform.MaxSteps`, `Deform.ToleratedError`, `Deform.MaxIterations`, `Deform.ArcLengthControl` and similar can be set. Put both changes in one `set_values` list.
- **Editing a phase does not change later phases that have their own (explicit) value**; only inherited (null) values follow. After an edit, check the later phases (`compare_phases`, `check_model(check="phase_chain")`) and set or copy the value where it must hold.
- **PLAXIS cannot report design approach material links.** `factor_links` shows only links made through this server; an empty list does not prove there are none. Confirm others in PLAXIS's Design approaches window.
- **Output names whole structures**, phases without results are refused rather than read as zeros, and only stored steps have results.
- **Plots keep their kind.** A structure plot (`create_plot(kind="structure")`) takes structure results; Output's model plot (Plot_1) takes soil results, shown as shadings when the plot showed only the mesh. Structure results go on a structure plot: `export_plot` refuses them on Plot_1 (`STRUCTURE_PLOT_NEEDED`), because PLAXIS would make it a structure plot for as long as Output runs. `open_results` and `open_project(target="output")` close Output's project first, so a reopened or other project gets a fresh model plot. If PLAXIS still says Plot_1 "requires 'Plate'" for soil results, only restarting PLAXIS Output helps: ask the user to close it, then `open_results`; meanwhile read soil values with `get_results`. `zoom` takes `"full"`, an object name, or `{"box": [[x1, y1], [x2, y2]]}` / `{"point": [x, y]}`. After an export the plot's result type, plot type and scale are put back where PLAXIS allows (a plot type "None" cannot be set again, and a structure plot may rescale itself when the zoom resets; `not_restored` lists what stayed); the plot stays on the exported phase.
- **Output reads saved results**: save after calculating, before `open_results`.

## When something goes wrong

- Connection fails: `status` explains why (program not running, scripting server off, wrong port or password, a dialog open in PLAXIS). Ask the user to fix it in PLAXIS (e.g. enable the remote scripting server, answer the dialog), then `connect`. Do not loop retries.
- A project saved by a newer PLAXIS version cannot be opened by an older Input or Output: tell the user.
- A tool reports a dialog open in PLAXIS: quote it and ask the user to answer it in PLAXIS.
- A job failed: its error is returned as a tool error with the job id; read the message, check the model state (e.g. `compare_phases` after a copy) before trying again.
