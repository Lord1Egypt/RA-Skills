# Reading results in PLAXIS Output

## Getting Output ready

- Output reads **saved** results: save the project after calculating, then `open_results(phase)` (opens Input's project in Output and connects the output side) or `open_project(path, target="output")` (any saved project, Input untouched).
- A large model can take a minute or two to load in Output. If Output tools say it is still loading, wait and retry; do not reopen.
- Before extracting, make sure Output shows the intended project (`project_info(target="output")`), especially when several models (e.g. design cases) are compared. Output does not know the phase chain or calculation status: read those from Input (`list_phases`, `calculation_log`).
- A project saved by a newer PLAXIS version than Output cannot be opened: tell the user.

## Which phases and steps

- `list_steps(phases="all")`: per phase the step count, whether results exist, reached values and whether it stopped short (`incomplete`, SumMstage below 1). Report incomplete phases and phases without results before extracting anything.
- **Phases without results are refused, not read as zeros**, and exports skip them (listed under `no_results`). Never fill a table with values for them.
- **Only stored steps have results.** Usually that is the last step of each phase; `step` defaults to the last. `list_steps(phase, limit=...)` pages through a phase's steps.
- For a safety phase, the result of interest is the reached `SumMsf` (`list_steps(phase)`), and `get_curve(x="Soil.Utot", y="SumMsf", coords=[x, y])` to check it levelled off.
- Pick the phases that answer the question: the stages governing wall forces (often the deepest excavation, over-excavation allowance, strut removal stages, long-term), deflections at each excavation stage (from the serviceability model), accidental cases separately.

## Names in Output

- **Output names whole structures**: Input's wall pieces `Plate_1_1`, `Plate_1_2` ... are one Output object `Plate_1`; struts are `NodeToNodeAnchor_1`, ... `list_structures(phase)` lists them with extent, node count and orientation (vertical plates are usually walls), with inactive ones listed apart. Use the names it returns; do not derive them from Input.
- Identify walls and struts by position (x of a wall, y of a strut) and tell the user which object is which (e.g. "Plate_1 = left wall at x = -15").
- A structure extended after it was first built (e.g. a deeper toe) is a separate Output object; export both and join them top to bottom, checking there is no gap or repeated node.
- **Inactive structures have no results** in a phase (e.g. a strut already removed, a wall not yet installed); they are reported as inactive, not as zeros.

## Reading values

- `list_result_types(group="Plate")` (or `"NodeToNodeAnchor"`, `"EmbeddedBeam"`, `"Soil"`, `"Interface"`) gives the exact names; do not guess. Common plate types: `Plate.Nx2D`, `Plate.Q2D`, `Plate.M2D`, `Plate.Ux`, `Plate.Uy`, `Plate.Utot`, and PLAXIS's envelopes `Plate.MEnvelopeMax2D`, `Plate.MEnvelopeMin2D` (similar for N and Q).
- `get_results` takes one result group per call:
  - one `phase`: values per node with X, Y, plus min/max and where in `summary` (`summary_only=true` for just that);
  - several `phases`: min/max per phase and the envelope over them, with the phase of each extreme;
  - `at` (points) or `along` (a line with `points`): soil values at coordinates, null where there is no soil (excavated or outside the mesh). Useful for e.g. effective horizontal stress beside a wall or settlement behind it.
- **Envelopes**: PLAXIS's own envelope result types accumulate over the calculation history, so they depend on the path that led to the phase. For an envelope over a defined set of stages, use `get_results(phases=[...])` or `export_results(kind="structures", combined=true)`, which take the min/max over the listed phases only, and say which phases were included.
- Accidental cases and the main sequence are usually enveloped separately and then compared; follow the user's reporting format.

## Units and signs

- Plate forces are per metre run: N and Q in kN/m, M in kNm/m; displacements in m (convert to mm when reporting, and say so). Check `project_info` if the project uses other units.
- For piles or struts at a spacing, results are per metre of model width: multiply by the spacing for the force per pile or per strut, and state that you did. Check the unit Output gives for anchor forces.
- **Axial force**: negative is compression (plates and anchors).
- **Bending moment and shear signs depend on each plate's local axis**, i.e. the direction its line was drawn. Two walls drawn in opposite directions give mirrored signs for the same physical behaviour. Compare walls by the side in tension or by magnitude, and state the convention used.
- **Horizontal displacement** `ux` is positive in +x: a left wall moving into the excavation shows positive ux, a right wall negative.

## Factored results

- Check how a phase was factored before reporting: its design approach in Input (`read_values(paths=[phases], properties=["DesignApproach"])`), and whether the material factors were really applied (compare with an unfactored result; identical values mean they were not).
- For DA1-C1\* the effects still need multiplying by 1.35 (see `design-approaches.md`). Always say whether results are unfactored, factored in the model, or multiplied afterwards.

## Exports

- `export_results` writes CSV under the working directory (`folder`, default `exports`; `prefix` names the files; `overwrite=true` replaces):
  - `kind="structures"`: PLAXIS's structure tables per phase and structure, with `quantities` `"forces"` (N, Q, M with PLAXIS's envelopes) and/or `"displacements"` (ux, uy, utot); `combined=true` writes one file per quantity for all phases (one row per node and phase); the min/max per phase and the envelope over the phases are in the reply (`per_phase`, `envelope`), not in the file.
  - `kind="anchors"`: X, Y and N of every anchor per phase.
  - `kind="table"`: any `result_types` of one group for `objects`, all phases in one file.
- It runs as a job; follow `job_status`. Report `no_results` and inactive structures from the result.
- Keep tables out of the chat: give the file path and the min/max per structure.

## Combining models with different meshes

Separately meshed models (e.g. different design cases, or after a toe extension) have different node elevations along a wall, so tables cannot be combined row by row. Pick one model as the reference, interpolate the other model's values linearly along the wall onto the reference elevations (keeping element boundaries in mind), check that the peaks did not change materially (compare raw and interpolated extremes), and tell the user what was aligned and how much the peaks moved. Within one model (main stages and its branches) rows line up and need no alignment.

## Plots

- `list_plots()` first: open plots with result type, plot type, phase, step and scale.
- **A plot keeps the kind of results it was created with.** The model plot (usually `Plot_1`) shows soil results; for wall diagrams make a structure plot: `create_plot(kind="structure", objects=["Plate_1"])`, then `export_plot(plot=<new>, result_type="Plate.M2D", ...)`. A refused result type means the plot is of the wrong kind; if the model plot itself only accepts structure results, close Output and open the results again from Input.
- Scripting cannot close plots or add a structure to an existing structure plot: tell the user which plot tabs you created, and reuse them.
- `export_plot` sets phase, step, result type, plot type, scale, zoom, hidden/shown objects and frame for the picture and puts the plot back afterwards. Structure diagrams are scaled to the structures by default.
- **Use a landscape size** (e.g. 1600 x 1000): PLAXIS fits zooms into a landscape window, and a portrait export shows far more than the zoom.
- Several walls in one structure plot: export each with `hide=[other walls]` and `zoom={"object": wall}`. PLAXIS's max/min box ignores hidden objects, so take per-wall extremes from `shown_min_max` in the reply (or from the CSV), or turn the title box off with `frame={"title": false}`. `frame` (title, legend, rulers, axes) changes the plot's own settings; without it the picture keeps what the plot already shows, which may be no title box. Turn the rulers on to see the extent shown after a zoom. For a clean picture use a one-wall structure plot.
- `create_plot(kind="cross_section", start=[x1, y1], end=[x2, y2])` gives a cross-section through soil results.
- Plots change the user's Output window; mention what you changed.

## Saving while Output is open

Output can hold result files open, which makes an Input save incomplete. Close the project in Output (`close_project(target="output")`) before saving a calculated model if a save reports `SAVE_INCOMPLETE`, then reopen the results.
