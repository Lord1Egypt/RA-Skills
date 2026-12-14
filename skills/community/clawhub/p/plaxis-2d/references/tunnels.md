# Tunnels (PLAXIS 2D)

Bored tunnels in plane strain: building the tunnel and its lining, the excavation methods, and reading lining forces and settlements. Agree the method and its parameters (target volume loss, grout pressure) with the engineer; they are design choices.

## Build

- `create_tunnel(center=[x, y], radius=r, material="<lining plate set>")` makes a circular tunnel centred at `center`, generates it, and puts a plate, positive and negative interfaces and a contraction on every segment (`lining` chooses which). The reply gives the model features of the lining (`Plate_n`, `PositiveInterface_n`, `NegativeInterface_n`, `LineContraction_n`), the centre, box and radius. Create the lining material first (`create(kind="material", material_type="plate", properties={"MaterialType": "Elastic", "EA1": ..., "EI": ..., "w": ..., "StructNu": ...})`).
- PLAXIS places a tunnel by a reference point that is not the centre (for a circle, the invert); `create_tunnel` corrects for it and `list_tunnels` reports both. Moving a tunnel later: `set_values` on the tunnel's `x`/`y` (the reference point), then `run_command(command="generatetunnel", path="<tunnel>")`.
- `list_tunnels()` describes every tunnel: centre, size, segments, which lining features each segment has, and the model features. It switches Input to structures mode (tunnels are listed only there).
- Segmental linings: a smeared plate per metre run (`EA1`, `EI` of the ring, often reduced for joints) is usual; record the reduction used. Short- and long-term lining sets swapped by staged `Material` are common.
- Interfaces around the lining model the soil-lining contact; their strength comes from the adjacent soil's `Rinter`. An interface whose `Material` reads null (MaterialMode "from adjacent soil") takes the adjacent soil's material; a named material overrides it. New soil materials default to rigid interfaces (`InterfaceStrengthDetermination` "Rigid", Rinter 1): agree a reduced value with the engineer (set `InterfaceStrengthDetermination` "Manual" first, then `Rinter`) and record it.
- The soil inside the tunnel becomes its own clusters after meshing: find them with `list_objects(kind="soil", phase=..., x_range=[xmin, xmax], y_range=[ymin, ymax])` using the tunnel's box (`mode="inside"`). Refine the mesh near the tunnel and say what you used: a finer `generate_mesh` factor, or a smaller `CoarsenessFactor` on the lining's polycurves in mesh mode (`set_mode(mode="mesh")`, then `set_values(changes=[{"path": "Polycurve_1", "property": "CoarsenessFactor", "value": 0.15}])`; lines with plates already default to 0.25, so only a value below that (read `before` in the reply) refines; in mesh mode the polycurve is split into pieces `Polycurve_1_1` ..., which the reply lists in `applied_to`). The polycurves are in `segments_features` of `create_tunnel`, or `model_features.polycurve` of `list_tunnels` (which also gives the lining's `plate_material`).

## Staged construction

In staged construction the lining features are split into pieces (`Plate_3_1`, `LineContraction_3_1` ...) that hold the staged values. `set_values` with a feature's own name (`LineContraction_3`) writes to all its pieces; `set_active(objects=["<tunnel>"], phases=[...])` switches every lining feature of the tunnel at once. Like any geometric object, the tunnel also carries groundwater flow boundaries on its lines, which `set_active` switches too (the reply lists them in `flow_boundaries_switched`), and it sets the interfaces' flow settings; for a phreatic (not flow) calculation that does not matter. To switch only the plates, name them (`Plate_3`, `Plate_4`).

### Contraction (volume loss) method

1. Excavation phase: deactivate the soil clusters inside the tunnel, set their water conditions `"Dry"`, activate the lining (`set_active` on the tunnel or on its plates and interfaces), and set the contraction `C` (in %) on its line contractions: `set_values(changes=[{"path": "LineContraction_3", "property": "C", "value": 0.5, "phase": "Phase_2"}, ...])`.
2. `C` is the reduction of the lining's cross-section area in %, which for a circular tunnel is close to the volume loss; the ground's volume loss comes out smaller or larger depending on the soil, so check it from the results (below) and agree the target with the engineer.
3. `C` is a total, not an increment: a later phase that inherits the same `C` adds no further contraction (Output's `Plate.Ctunnel` stays at the value reached). Leave it as set unless the engineer decides otherwise, and read it per phase with `list_objects(kind="line_contraction", phase=...)` or the phase-chain check (kind `line_contraction`).

### Grout pressure method

1. Excavation phase: deactivate the soil clusters inside the tunnel and give their water conditions `"User-defined"` pressures that stand for the grout and face pressure: `Pref` (the pressure at the level `RefPos`, compression negative, e.g. -150 kPa) and `Pinc` (its increase per metre of depth below `RefPos`, also negative for compression growing downward, e.g. -10 kPa/m). `RefPos` is a y level, usually the crown: then the pressure at the invert is `Pref + Pinc x diameter` (-150 - 10 x 6.35 = -213.5 kPa). After calculating, check it in Output: the inactive clusters have no results, so read the total normal stress of the soil just outside the lining (`Soil.SigyyT` just above the crown, just below the invert); it should be close to those pressures. `Soil.SigxxT` just outside the springlines (at the centre's level) is a third check: `Pref + Pinc x radius`.
   With grout pressures close to or above the soil's own stresses, the next phase (lining on, clusters Dry, pressure gone) can lift the tunnel and the surface a little; report it as seen and let the engineer judge the pressures. Set `Conditions` first, then the three values, in one `set_values` call per phase. The lining is not active yet.
2. Lining phase: activate the lining, and set the tunnel clusters' water conditions `"Dry"`. `set_active` on the tunnel also switches on its line contractions: check their `C` is 0 there (a model first built for the contraction method may still hold a value), or activate only the plates and interfaces.
3. `Pref`, `Pinc` and `RefPos` act only where `Conditions` is User-defined: the comparison tools skip them elsewhere, and `read_values` lists them under `not_used` (PLAXIS keeps old values in them).

### Other methods

- The stress reduction (beta) method needs a phase that stops at part of the unloading (a reduced ΣMstage). The tools do not offer that setting; agree another method or ask the engineer to set it in PLAXIS.
- Two or more tunnels: build them in their real order, each with its own excavation and lining phases; the second tunnel's phases start from the first tunnel's completed state.
- Surface loads and adjacent structures: add them in the phase they really appear (often before tunnelling for existing buildings).

## Results

- Lining forces: Output names each lining plate as a whole structure (`list_structures`). Read `Plate.Nx2D` (hoop force), `Plate.M2D` and `Plate.Q2D` per tunnel with `get_results(objects=[...the tunnel's plates...], ...)` or `export_results(kind="structures", ...)`. For a lining plot, make a structure plot (`create_plot(kind="structure", objects=[the plates])`) and export that; a plate result on the model plot is refused because it would stop that plot showing soil results. Report the hoop force and the bending moment together (the lining is checked for N with M), per metre run, and the phase of each extreme.
- Lining deformation: `Plate.Ux`/`Plate.Uy` give the change of shape (diameter change = difference of opposite points).
- Surface settlement: `get_results(result_types=["Soil.Uy"], phase=..., along=[[x1, ground level], [x2, ground level]], points=...)` gives the settlement trough (ground level and model width from `project_info`'s `extents`, taken from the soil itself: `from` says so); settlement is negative `Uy`, so the largest settlement is the `min` (`min_at`), not the `max`. Report it and where it is.
- Volume loss: `get_results(result_types=["Soil.Uy"], phase=..., along=[[x1, ground], [x2, ground]], points=201, summary_only=true)` gives the trough area as `integral.Uy` (trapezoidal, m3/m, negative for settlement); divide its size by the tunnel's area (pi r^2, from `list_tunnels`). The model should be wide enough for the trough to reach zero. Compare it with the target, and say over which width it was integrated; for a half model, double the half trough area or halve the tunnel area.
  - Several tunnels: each tunnel's volume loss is the trough *increment* of its own excavation phase: add `relative_to="previous"` (each phase minus its own previous phase, so one call with `phases=[...]` covers every tunnel) or `relative_to="<phase>"`, and use each phase's `integral`.
  - If the settlement at the model's sides is not zero, the integral also counts that uniform offset (`ends` gives the values at both ends, `edge_warning` flags it): report the edge values, and either subtract the offset (the edge settlement times the width) with a note, or widen the model so the trough dies out.
  - With displacements reset to zero in a phase (PLAXIS's default for the first phase after the initial phase: `create_phase` lists it), troughs from it on count from that phase only; `relative_to="previous"` gives such a phase as it is, and an explicit `relative_to` must not cross it.

## Checks for tunnel models

- After changing a calculated phase, the tools mark it and the phases after it for calculation (`marked_for_calculation`); calculate them before reading results.
- Per phase: tunnel clusters inactive from their excavation phase; their water conditions as intended (Dry, or User-defined with the grout pressures); lining active from its phase; contraction values as agreed (`check_model(check="phase_chain")` lists `line_contraction` and water condition changes).
- Lining material and its stiffness per metre run; short/long-term swaps in the right phases.
- The model boundaries far enough from the tunnels (several diameters to the sides and below) that the settlement trough and lining forces are not affected.
