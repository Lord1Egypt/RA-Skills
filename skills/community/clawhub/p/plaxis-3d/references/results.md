# Reading results in PLAXIS 3D Output

## Getting Output ready

- Output reads **saved** results: save the project after calculating, then `open_results(phase)` (opens Input's project in Output and connects the output side) or `open_project(path, target="output")` (any saved project, Input untouched).
- A large model takes a while to load in Output, and each phase is loaded on its first read (10-20 s on a 170k-node model, then about 1 s per read). If Output tools say it is still loading, wait and retry; do not reopen.
- Before extracting, make sure Output shows the intended project (`project_info(target="output")`, and any `output_notice`), especially when several models (e.g. design cases) are compared. Output does not know the phase chain or calculation status: read those from Input (`list_phases`, `calculation_log`).
- A project saved by a newer PLAXIS version than Output cannot be opened: tell the user.

## Which phases and steps

- `list_steps(phases="all")`: per phase the step count, whether results exist, reached values and whether it stopped short (`incomplete`, SumMstage below 1). Report incomplete phases and phases without results before extracting anything.
- **Phases without results are refused, not read as zeros**, and exports skip them (listed under `no_results`). Never fill a table with values for them.
- **Only stored steps have results.** Usually that is the last step of each phase; `step` defaults to the last.
- For a safety phase, the result of interest is the reached `SumMsf` (`list_steps(phase)`), and `get_curve(x="Soil.Utot", y="SumMsf", coords=[x, y, z])` to check it levelled off. At `coords` only stored steps have values, and the InitialPhase has none; a curve point (`point`) has every step.
- Pick the phases that answer the question: the stages governing wall forces (often the deepest excavation, strut removal stages, long-term), deflections at each excavation stage (from the serviceability model), accidental cases separately.

## Names in Output

- **Output names whole structures, with the names given in Input** (a plate drawn as `Polygon_7` may be `Plate_7`, or `Dwallpanel1` if it was renamed): Input's staged pieces `Plate_7_1`, `Plate_7_2` ... are one Output object. Struts are `NodeToNodeAnchor_1`, ...; soil clusters `Soil_1`, `Soil_2` ...
- `list_structures(names_only=true)` lists the names at once. `list_structures(phase, kinds=[...])` adds each structure's x/y/z range, node count and shape ("vertical, in the plane x = -100", "horizontal (slab)", "vertical, curved or bent in plan" for a shaft lining, "along x" for a strut ...), with inactive ones apart. It reads every structure's coordinates, so on a big model limit `kinds` and expect a few seconds per structure.
- Identify walls, slabs and struts by position and tell the user which object is which (e.g. "Dwallpanel1 = west half of the shaft lining, x -14 to 0").
- **Inactive structures have no results** in a phase (e.g. a strut already removed, a slab not yet cast); they are reported as inactive, not as zeros.

## Reading values

- `list_result_types(group="Plate")` (or `"Beam"`, `"EmbeddedBeam"`, `"NodeToNodeAnchor"`, `"FixedEndAnchor"`, `"Cable"`, `"Geogrid"`, `"Interface"`, `"Soil"`) gives the exact names; do not guess, and there are no 2D names (`M2D`, `Nx2D` ...).
  - Plates: `N11`, `N22` (normal forces), `Q12` (in-plane shear), `Q13`, `Q23` (shear forces), `M11`, `M22` (bending moments), `M12` (torsion), each with PLAXIS's `EnvelopeMin`/`EnvelopeMax`, plus `Ux`, `Uy`, `Uz`, `Utot`.
  - Beams and embedded beams: `N`, `Q12`, `Q13`, `M1` (torsion), `M2`, `M3` (bending), embedded beams also `Tskin`, `Ffoot`; anchors and cables: `N`.
  - Soil: displacements `Utot`, `Ux`, `Uy`, `Uz`, stresses `SigxxE` ... (effective), pore pressures, and more.
- `get_results` takes one result group per call:
  - one `phase` and `objects`: values per node with X, Y, Z, plus min/max and where ([x, y, z]) in `summary` (`summary_only=true` for just that);
  - several `phases`: min/max/abs_max per phase (abs_max is the signed value of largest magnitude) with where each extreme is (`min_at`/`max_at` [x, y, z], and the object when several are given) and the envelope over them, with the phase of each extreme;
  - `at` (points [x, y, z]) or `along` (a line [[x1, y1, z1], [x2, y2, z2]] with `points`): soil values at coordinates, null where there is no soil (excavated, inside a structure, outside the mesh). Use these for settlement troughs, wall-side stresses, heave at formation level.
  - **The whole soil body is refused** (a 3D mesh can have 750k nodes; reading it takes minutes): name soil clusters in `objects`, or use `at`/`along`, or `export_results(kind="table")` as a job.
- **Envelopes**: PLAXIS's own envelope result types accumulate over the calculation history, so they depend on the path that led to the phase. For an envelope over a defined set of stages, use `get_results(phases=[...])` or `export_results(kind="structures", combined=true)`, which take the min/max over the listed phases only, and say which phases were included.
- Accidental cases and the main sequence are usually enveloped separately and then compared; follow the user's reporting format.

## Local axes, units and signs

- **Plate forces are per unit width** (kN/m, kNm/m) **in the plate's local axes**, not in global x/y/z. The local 1- and 2-axes lie in the plate; axis 3 is its normal. Which local axis runs vertically depends on how the surface was drawn, and two panels of one wall can differ. Before reporting "the vertical bending moment", check on one panel: for a wall spanning vertically between supports, the moment whose distribution follows the support levels is the vertical one; compare M11 and M22 profiles down a vertical line (`get_results` on the plate, then sort by Z at one x/y), or look at the local axes in Output. State which component you report.
- Beams: N, Q in kN, M in kNm; M2 and M3 are about the beam's local 2- and 3-axes.
- **Axial force**: negative is compression (plates N11/N22, beams, anchors).
- Bending moment and shear signs follow the local axes; compare panels by magnitude or by the side in tension, and state the convention.
- Displacements in the project's length unit (usually m; convert to mm when reporting, and say so). `Ux`, `Uy`, `Uz` are global: for a wall, the displacement towards the excavation is the component normal to that wall.
- Struts and piles are modelled individually in 3D (not per metre run): anchor and beam forces are per element. A wall modelled as a plate is still per unit width.

## Factored results

- Check how a phase was factored before reporting: its design approach in Input (`read_values(paths=[phases], properties=["DesignApproach"])`) or `design_approach` in Output's `list_phases`, and whether the material factors were really applied (compare with an unfactored result; identical values mean they were not).
- For DA1-C1\* the effects still need multiplying by 1.35 (see `design-approaches.md`). Always say whether results are unfactored, factored in the model, or multiplied afterwards.

## Exports

- `export_results` writes CSV under the working directory (`folder`, default `exports`; `prefix` names the files; `overwrite=true` replaces):
  - `kind="structures"`: PLAXIS's structure tables per phase and structure (default: all plates), with `quantities` `"forces"` (plates N11 ... M12, beams N ... M1, with PLAXIS's envelopes) and/or `"displacements"` (ux, uy, uz, utot); `combined=true` writes one file per quantity and structure type for all phases. The reply has min/max per phase and the envelope over the phases with the location of each extreme.
  - `kind="anchors"`: X, Y, Z and N of every node-to-node anchor, fixed-end anchor and cable per phase.
  - `kind="table"`: any `result_types` of one group for `objects` (soil clusters too), all phases in one file.
- It runs as a job; follow `job_status`. Report `no_results` and inactive structures from the result.
- Keep tables out of the chat: give the file path and the min/max per structure with location.

## Combining models with different meshes

Separately meshed models (e.g. different design cases) have different nodes, so tables cannot be combined row by row. Pick one model as the reference, interpolate the other model's values onto the reference points (along a vertical line of the wall, or on a grid of the panel), check that the peaks did not change materially (compare raw and interpolated extremes), and tell the user what was aligned and how much the peaks moved. Within one model (main stages and its branches) rows line up and need no alignment.

## Plots

- `list_plots()` first: open plots with result type, plot type, phase, step and scale.
- **A plot keeps the kind of results it was created with.** The model plot (usually `Plot_1`) shows soil results; for plate and beam diagrams make a structure plot: `create_plot(kind="structure", objects=["Dwallpanel1"])`, then `export_plot(plot=<new>, result_type="Plate.M11", ...)`. A refused result type means the plot is of the wrong kind.
- **Cross-sections**: `create_plot(kind="cross_section", start=[x1, y1, z1], end=[x2, y2, z2])` cuts a vertical plane through the line (or a plane through `through=[x, y, z]` as well). Make cross-sections for soil results before showing structure results in that Output session: a section created afterwards may only take structure results.
- Scripting cannot close plots or add a structure to an existing structure plot: tell the user which plot tabs you created, and reuse them.
- `export_plot` is a job (10-30 s on a big model): it sets phase, step, result type, plot type, scale, camera `view`, `zoom`, hidden/shown objects and frame for the picture, exports, and puts plot type, result type, scale and frame back afterwards (the phase shown and the camera view stay changed). PLAXIS may leave the old scale in the plot title while the drawing uses the new one; `scale_note` says so. Structure diagrams are scaled to the structures by default. If the call returns before the export is done, call `export_plot(job_id=...)` to get the image.
- A structure plot shows the whole model box: zoom to the structure (`zoom={"object": "Dwallpanel1"}` or a 3D box) and pick a `view` that looks at its face (`"front"`, `"right"`, `"top"` ...; look at the image and adjust). PLAXIS frames a zoom loosely (with a wide margin); hide other objects to make the structure stand out.
- The extremes in a plot's title can differ a little from `get_results` at nodes: the plot shows PLAXIS's drawn (interpolated, or stress-point) values. Quote `get_results` for design values.
- **Use a landscape size** (e.g. 1600 x 1000).
- Several structures in one plot: export each with `hide=[others]`. PLAXIS's max/min box ignores hidden objects, so take per-structure extremes from `shown_min_max` in the reply (or from the CSV), or turn the title box off with `frame={"title": false}`.
- Plots change the user's Output window; mention what you changed.

## Saving while Output is open

Output can hold result files open, which makes an Input save incomplete. Close the project in Output (`close_project(target="output")`) before saving a calculated model if a save reports `SAVE_INCOMPLETE`, then reopen the results. A project opened in Output with `open_project(target="output")` holds its result database: `save_project` refuses (`SAVE_BLOCKED`) until it is closed there.
