# Modelling practice (PLAXIS 3D)

General good practice for building and reviewing 3D models, with emphasis on deep excavations, shafts and retaining walls. Where the user's design basis or standards differ, follow the user and mention the difference.

## When 3D, and how big

- 3D is used where plane strain does not hold: shafts and cofferdams, excavation corners, short or irregular excavations, piled rafts, tunnels with junctions, struts and piles at large spacing, loads of limited extent. If the problem is genuinely plane strain or axisymmetric, PLAXIS 2D is faster and easier to check: say so.
- Use symmetry when geometry, loads and stratigraphy allow it (a quarter or half model), with the symmetry planes normally fixed and closed to flow. State the symmetry used; forces in members on a symmetry plane need care (half-stiffness, half-loads).
- Extents: wide and deep enough that the boundaries do not influence the result (as a rough guide several times the excavation depth on each side, and well below the wall toe). Check by looking at displacements near the boundaries.
- Model size drives everything (meshing, calculation, Output). Keep detail where it matters (walls, supports, the excavation) and coarse elsewhere.
- Units: check `project_info` (commonly kN, m, s or day). Water unit weight usually 10 kN/m3 (or 9.81).

## Soil

- Build stratigraphy from boreholes (`create(kind="borehole", x=..., y=...)`) and soil layers (`create(kind="soil_layer", top=..., bottom=...)`: the levels at every borehole; or `thickness`); then assign materials (`set_values` on `Soillayer_n.Soil`, property `Material`). Several boreholes interpolate layer boundaries between them. The model extent is set with `create(kind="model_extent", points=[[xmin, ymin], [xmax, ymax]])`.
- Soil volumes can also be made by extrusion (`create(kind="extrusion", on=[surfaces], vector=[0, 0, -h])`), e.g. for treated ground, backfill or plugs.
- Choose the constitutive model for the purpose: Mohr-Coulomb for simple cases; Hardening Soil or HS small for excavation-induced displacements; undrained behaviour for soft clays in the short term (Undrained A with effective strength, Undrained B with `sURef`, or Undrained C). State which drainage type each layer uses.
- Check every material for plausible unit weights, stiffness, strength, dilatancy, `Rinter` and K0. Report values that look out of range; do not change them unasked.
- Different conditions (drained/undrained, treated ground, backfill) are often separate material sets swapped in by staged `Material`. Check which set each volume uses in each phase with `read_values(..., properties=["Material"], phases=[...])`.

## Excavation geometry

- Draw surfaces (horizontal polygons at excavation and slab levels, vertical surfaces at wall lines) so the soil is cut into volumes that can be excavated or backfilled exactly. Plates and plain surfaces cut soil volumes; beams and anchors do not.
- Shafts: a circular lining is usually a polycurve extruded down (`run_command` with PLAXIS's polycurve commands, or `create(kind="extrusion")` of lines), or panels for a diaphragm-wall shaft; ring beams are beams along the circumference. Use enough segments for the curvature that matters.

## Walls, linings and slabs (plates)

- Diaphragm walls, secant/contiguous piles (smeared), sheet piles, linings and slabs are plates: `d` (thickness), `Gamma` (unit weight), and stiffness `E1`, `StructNu12`, isotropic (`Isotropic` true) or anisotropic (`E2`, `G12`, `G13`, `G23` set separately). Anisotropic stiffness is common for diaphragm-wall panels (reduced stiffness across panel joints) and smeared piles (no stiffness between piles horizontally): read both directions and check which local axis is which on the actual plates.
- Plate weight: the plate replaces soil that still occupies the mesh volume, so a common approach is to enter the weight in excess of the soil it displaces. Check what the user's practice is.
- Concrete cracking and creep are often represented by reduced stiffness (separate short-term and long-term material sets). The reduction is a design choice: read both sets and report the actual ratio, or ask, rather than assuming one.
- Slabs that should not transfer moment to the wall need connection details (e.g. a gap, a hinge strip of reduced stiffness); a design choice.

## Struts, walers, ring beams and anchors

- Struts: node-to-node anchors between walls (material `EA`), or beams when bending matters (material `A`, `E`, `I2`, `I3`, `Gamma`; beam materials need `CrossSectionType` `"userdefined"` for own section values). In 3D each strut is modelled at its true position: no out-of-plane spacing.
- Walers and ring beams: beams along the wall at the strut level; check that struts connect to the waler (shared points) and the waler to the wall.
- Prestress: in the installation phase set `AdjustPrestress = true` and `PrestressForce` (negative = compression in PLAXIS's convention; check the unit). In later phases `AdjustPrestress` is normally false so the strut force develops freely.
- Ground anchors: a node-to-node anchor (free length) plus an embedded beam (grout body); prestress in the free length.
- Struts and anchors should be active from their installation phase until their removal phase; check the activation table.

## Piles and kingposts (embedded beams)

- Embedded beams with axial skin resistance, base resistance and a diameter or section; check the connection to the structure (rigid, hinged, free) and the resistances. Check also that the pile head connects to the slab or cap it carries.

## Interfaces

- Put interfaces on the soil sides of walls (positive and negative) to model wall-soil friction (strength from `Rinter` or an interface material) and, if wanted, a hydraulic cut-off.
- Extend interfaces a little below the wall toe when stress concentrations at the toe matter (common practice).
- Activate interfaces with the wall. For flow, see `staged-construction-and-water.md` ("Walls and flow").

## Loads

- Surcharges are surface loads (`create(kind="surface_load", ...)`, `Distribution` `"uniform"` with `sigx`, `sigy`, `sigz`, or `"perpendicular"` with `sign_ref`); building or column loads are point or line loads. Negative `sigz`/`qz`/`Fz` acts downward.
- Variable loads need a load factor label in each phase where design approach factors should act (see `design-approaches.md`).
- Typical construction surcharge is applied before excavation and kept active.

## Mesh

- The mesh settings live on `Model.MeshOptions` (`inspect("Model.MeshOptions")` reads them; Coarseness 0.1 very coarse, 0.075 coarse, 0.05 medium, 0.035 fine, 0.025 very fine).
- `generate_mesh(element_size_factor=..., enhanced_refinement=..., settings={...})`: `element_size_factor` is PLAXIS's `Coarseness` (relative element size: 0.1 very coarse, 0.075 coarse, 0.05 medium = PLAXIS's default, 0.035 fine, 0.025 very fine); `settings` can also give `UseEnhancedRefinements`, `EMRGlobalScale`, `EMRMinElementSize`, `UseSweptMeshing`. To remesh like before, read the current settings (`inspect("Model.MeshOptions")` or `project_info`, or ask the user) and pass the same values.
- Refine locally (on surfaces, lines and volumes in PLAXIS's mesh mode) around walls, toes, struts and excavation corners rather than globally. Check that results do not change materially with a finer mesh for critical cases.
- Every geometry change needs a new mesh before calculating, and changes staged object names: re-find them by position after meshing.
- `project_info` shows the element and node count: tell the user what it means for calculation time.

## Numerical control

- Start with PLAXIS's default iteration parameters on every phase (`Deform.UseDefaultIterationParams = true`). Do not relax settings pre-emptively.
- To change iteration settings, set `Deform.UseDefaultIterationParams = false` first; only then can `Deform.MaxSteps`, `Deform.ToleratedError`, `Deform.MaxIterations`, `Deform.DesiredMinIterations`, `Deform.DesiredMaxIterations`, `Deform.ArcLengthControl`, `Deform.MaxUnloadingSteps`, `Deform.MaxLoadFractionPerStep` be set. Put both changes in one `set_values` list.
- Phase settings such as `MaxCores`, `Solver` and `MaxStepsStored` affect speed and what Output can show; change them only with the user.
- When a phase fails, change only that phase, and only after reading the message and how far it got (`calculation_log`, `list_steps`):
  - "Not enough load steps": the step limit was reached; more steps (`Deform.MaxSteps`) may help, or the stage may be close to failure.
  - "Load advancement procedure fails" or "Soil body seems to collapse": may be numerical (options people try: switching arc-length control off, smaller load fraction per step, more iterations) or a real failure mechanism. Look at the deformed mesh and plastic points before relaxing anything; relaxing the tolerated error changes accuracy.
- Tell the engineer which settings were changed in which phases; recalculate the changed phase and every phase that depends on it.
- `ShouldCalculate` marks phases for calculation; set it only on the phases you mean to run.

## Housekeeping

- Keep identifications meaningful: phases by activity and level, materials by what they represent (e.g. "1.2 m D-wall, short term", "Strut S2 2x356UC").
- Give structures you will read in Output clear names when creating them (`name`): Output keeps them.
- Report unused materials, never-active objects and duplicate geometry to the user rather than deleting them.
- Record what was changed and why, so the user can review it.
