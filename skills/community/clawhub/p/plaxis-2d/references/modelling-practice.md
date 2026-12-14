# Modelling practice (PLAXIS 2D)

General good practice for building and reviewing models, with emphasis on deep excavations and retaining walls. Where the user's design basis or standards differ, follow the user and mention the difference.

## Project set-up

- Plane strain for long excavations and walls; axisymmetry only for genuinely axisymmetric problems. 15-noded elements are the usual choice for retaining wall problems.
- Model settings: `new_project` uses PLAXIS's defaults (in a standard set-up plane strain, 15-noded, kN/m/day). Check them with `read_values(paths=["Project"], properties=["ModelType", "ElementType", "UnitForce", "UnitLength", "UnitTime"])` and change them with `set_values` on `Project` before building.
- Units: check `project_info` (commonly kN, m and day). Permeabilities are in length per *time unit* of the project: with days, 1e-6 m/s is 0.0864 m/day. The soil material properties are `PermHorizontalPrimary` and `PermVertical` (`list_members` shows the rest of a material's names). Water unit weight usually 10 kN/m3 (or 9.81).
- Extents: set them with `new_project(extents=[xmin, ymin, xmax, ymax])` (or `run_command(command="initializerectangular", path="SoilContour", arguments=[xmin, ymin, xmax, ymax])` on an open project). Make them wide and deep enough that the boundaries do not influence the wall (as a rough guide several times the excavation depth on each side, and well below the wall toe). Check by looking at displacements and stresses near the boundaries.

## Stratigraphy and soil materials

- Build soil from boreholes (`create(kind="borehole", x=...)`) and soil layers (`create(kind="soil_layer", thickness=...)`), or from polygons. Levels are set per layer zone: `set_values` on `Soillayer_1.Zones[0]` `Top` (ground level), then the `Bottom` of every layer's `Zones[0]` (each layer's top follows the bottom of the layer above; `thickness` alone stacks layers down from level 0). Layer n's soil is `Soil_n` (in staged construction split into `Soil_n_1`, `Soil_n_2` ...); give it its material with `set_values(path="Soil_n", property="Material", value={"ref": ...})`. Read the levels back with `read_values`.
- Choose the constitutive model for the purpose: Mohr-Coulomb for simple cases; Hardening Soil or HS small for excavation-induced displacements (stiffness depends on stress level and unloading); undrained behaviour for soft clays in the short term (Undrained A with effective strength, or Undrained B with `sURef`, or Undrained C). State which drainage type each layer uses.
- K0: set `K0Determination` `"Manual"` and `K0Primary`; in PLAXIS 2D `K0Secondary` is read-only and follows `K0Primary`, so do not send it.
- Check every material for plausible unit weights, stiffness, strength, dilatancy, `Rinter` (interface strength reduction) and K0. Report values that look out of range; do not change them unasked.
- Different conditions (drained/undrained, treated ground, backfill) are often separate material sets swapped in by staged `Material`. Check which set each cluster uses in each phase with `read_values(..., properties=["Material"], phases=[...])`.

## Walls and permanent structures (plates)

- Retaining walls (diaphragm walls, secant/contiguous piles, sheet piles) and slabs are plates with `EA1`, `EI`, `w` (weight per m2 of plate area) and Poisson's ratio (`StructNu`), per metre run. For piles at spacing, smear stiffness and weight per metre run and record the spacing used, because results come out per metre run.
- Plate weight: the plate replaces soil that still occupies the mesh volume, so a common approach is to enter the weight in excess of the soil it displaces. Check what the user's practice is.
- Concrete cracking and creep are often represented by reduced stiffness (separate short-term and long-term material sets). The reduction is a design choice: read both sets and report the actual ratio, or ask, rather than assuming one.
- PLAXIS computes an equivalent thickness `d = sqrt(12 EI / EA)`; it may differ slightly from the nominal thickness.
- Slabs that should not transfer moment to the wall can be connected by hinges or by short anchors; slab ends and connection details are a design choice.
- Material names: PLAXIS names a material object after its `Identification` ("GIII deep" becomes `GIIIDeep`), and renaming the Identification can rename the object; use the name the reply gives.
- Plates and plain geometry lines split soil clusters; node-to-node anchors do not. Draw split lines at excavation levels and slab levels so clusters can be excavated or backfilled exactly.

## Struts and anchors

- Struts: node-to-node anchors between walls (or fixed-end anchors on a symmetry line or for one-sided supports). Material: `MaterialType` `"Elastic"`, `EA` (per strut) and `LSpacing` (out-of-plane spacing); PLAXIS divides by the spacing to get the stiffness per metre. A material's other parameters exist only once its `MaterialType` (anchors, plates) or `SoilModel` (soils) is set: `create(kind="material", ...)` sends those first, and `set_values` sees the new parameters after it changes them. A fixed-end anchor's direction and equivalent length are `Direction_x`/`Direction_y` and `EquivalentLength`: PLAXIS scales the direction vector to the equivalent length (direction (-1, 0) with length 12.5 reads back (-12.5, 0)); check them with `inspect`.
- Prestress: in the installation phase set `AdjustPrestress = true` and `PrestressForce` (negative = compression in PLAXIS's convention; in PLAXIS 2D it is per metre run, like the anchor force `N` in Output: a strut prestressed to 340 kN at 3.4 m spacing takes -100). In later phases `AdjustPrestress` is normally false so the strut force develops freely.
- Ground anchors: a node-to-node anchor (free length) plus an embedded beam or geogrid (grout body); prestress in the free length.
- `FMaxTens`/`FMaxComp` limit anchor forces when a capacity limit is wanted; otherwise leave anchors elastic.
- Struts and anchors should be active from their installation phase until their removal phase; check the activation table.

## Embedded beams

- Kingposts, piles and grout bodies: embedded beams with axial skin resistance, base resistance and diameter (or equivalent). Check the connection type and resistances.

## Interfaces

- Put interfaces on both sides of walls (positive and negative) to model wall-soil friction (strength from `Rinter` or an interface material) and, if wanted, a hydraulic cut-off.
- Extend interfaces a little below the wall toe when stress concentrations at the toe matter (common practice).
- Activate interfaces with the wall. For flow, see `staged-construction-and-water.md` ("Walls and flow").

## Loads

- Surcharges are line loads; building or column loads are point loads or line loads. Negative `qy`/`Fy` acts downward.
- Variable loads need a load factor label in each phase where design approach factors should act (see `design-approaches.md`).
- Typical construction surcharge is applied before excavation and kept active.

## Mesh

- `generate_mesh(element_size_factor, enhanced_refinement)`: the value is PLAXIS's mesh coarseness argument (smaller is finer; PLAXIS's "medium" is 0.06). To remesh like before, read the current mesh settings (`project_info` shows the mesh state) and pass the same value.
- Refine around walls, toes, anchors and excavation corners; check that results do not change materially with a finer mesh for critical cases.
- Every geometry change needs a new mesh before calculating, and changes object names: re-find clusters by geometry after meshing.
- Separately meshed models (e.g. two design cases) have different node positions along the wall; this matters when combining results row by row (see `results.md`).

## Numerical control

- Start with PLAXIS's default iteration parameters on every phase (`Deform.UseDefaultIterationParams = true`). Do not relax settings pre-emptively.
- To change iteration settings, set `Deform.UseDefaultIterationParams = false` first; only then can `Deform.MaxSteps`, `Deform.ToleratedError`, `Deform.MaxIterations`, `Deform.DesiredMinIterations`, `Deform.DesiredMaxIterations`, `Deform.ArcLengthControl`, `Deform.MaxUnloadingSteps`, `Deform.MaxLoadFractionPerStep` be set. Put both changes in one `set_values` list.
- When a phase fails, change only that phase, and only after reading the message and how far it got (`calculation_log`, `list_steps`):
  - "Not enough load steps": the step limit was reached; more steps (`Deform.MaxSteps`) may help, or the stage may be close to failure.
  - "Load advancement procedure fails" or "Soil body seems to collapse": may be numerical (options people try: switching arc-length control off, smaller load fraction per step, more iterations) or a real failure mechanism. Look at the deformed mesh and plastic points before relaxing anything; relaxing the tolerated error changes accuracy.
- Tell the engineer which settings were changed in which phases; recalculate the changed phase and every phase that depends on it.
- `ShouldCalculate` marks phases for calculation; set it only on the phases you mean to run.

## Housekeeping

- Keep identifications meaningful: phases by activity and level, materials by what they represent (e.g. "1.0 m diaphragm wall", "Strut level 2").
- Report unused materials, never-active objects and duplicate geometry to the user rather than deleting them.
- Record what was changed and why, so the user can review it.
