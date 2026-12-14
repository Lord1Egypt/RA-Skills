# Checklists

Run these with read-only tools and report the result as a table: passed / check this / blocking. Do not fix anything without the user's go-ahead.

## Before calculating

1. **Model and mesh**: `project_info` shows a mesh generated after the last geometry change, and its size (elements, nodes) fits the time available. Ask the user whether they edited the model by hand in PLAXIS since (the tools cannot see that).
   - **Model boundaries** (`list_objects(kind="model_boundaries", phase=...)`): sides normally fixed, base fully fixed (or as the user intends), symmetry planes normally fixed and closed to flow; flow boundaries of the box consistent with the water approach.
2. **Phase tree** (from `read_values` on `PreviousPhase`):
   - every phase's parent exists and is the intended previous stage; no stage is skipped;
   - branches (accidental cases, safety phases, alternatives) start from the intended stage;
   - identifications describe what each phase does.
3. **Chain**: `check_model(check="phase_chain", phases=[changed phases] or "all")`. Each phase's differences against its parent match its name; nothing reverts (backfill to original soil, removed strut back on, excavated soil back on); no phase flagged as staged from a suspect parent. Water differences in phases using pressures from the previous phase are ignored and fine.
4. **Calculation settings**:
   - initial phase: K0 procedure (or gravity loading where K0 is not appropriate);
   - construction phases: Plastic (or Consolidation where time matters);
   - safety phases: Safety, children of the stage checked, nothing continues from them;
   - pore pressure type per phase matches the water approach.
5. **Activation table** (`read_values(paths=[structures], properties=["Active"], phases=[...])`): each strut/anchor on from its installation phase to its removal phase; each accidental branch misses exactly the support it names; report elements that are never active.
6. **Prestress**: `AdjustPrestress` true and a `PrestressForce` of sensible sign and size in each installation phase; false afterwards unless intended.
7. **Excavated volumes**: every soil volume inside the excavation down to the stage's level is inactive (check by position with `list_objects(kind="soil", ..., z_range=..., phase=...)`; a forgotten piece of a cut volume is easy to miss in 3D), and their water conditions Dry (or otherwise consistent) in the same phase and later; `Active` not switched back on by a water condition change.
8. **Water**: global water level, water conditions of the soil volumes, surface flow boundaries, wells and drains (Active, Behaviour, Distribution and values) match each phase's excavation level and dewatering; walls' interfaces in flow are consistent with the intended cut-off.
9. **Materials**: no feature without a material; staged material changes (backfill, long-term stiffness, treated ground) in the right phases; drainage types match the analysis (drained/undrained); plate `d`, `Gamma`, `E1` (and `E2`, `G12`, `G13`, `G23` when anisotropic), beam `A`, `E`, `I2`, `I3` and anchor `EA` plausible, with the anisotropy directions matching each plate's local axes.
10. **Design approach** (`check_model(check="design_approach")`): the intended approach on the intended phases, none on the initial phase; factors as in the design basis; strength parameters linked to their labels (confirm hand-made links with the user); variable loads labelled in factored phases.
11. **Numerical control**: default iteration parameters unless a documented exception; `ShouldCalculate` true only on the phases to run.

## After calculating

1. Every phase run ended calculated. For each failed or stopped phase report PLAXIS's message, the step reached and the reached SumMstage (`calculation_log`, `list_steps`), and what you suggest; change settings only as agreed (see `modelling-practice.md`, "Numerical control").
2. Phases reported as calculated but with SumMstage below 1 (`incomplete`): state the value; do not call them OK.
3. Phases that were skipped (parent without valid results) or that were re-parented: calculate them in chain order before using any result downstream.
4. Safety phases: reached SumMsf, and that it levelled off (`get_curve`).
5. Save the project (closing the project in Output first if the save is incomplete).
6. Plausibility of results: wall deflection shape and magnitude, strut forces increasing as expected with excavation, symmetry where the model is symmetric, no unexpected jumps between consecutive stages, factored cases giving larger effects than unfactored ones.
7. Report results in tables with units, phase identification and `Phase_n`, structure names (Output) with their position, the location [x, y, z] of each extreme, which local component (e.g. M11 or M22) is reported, and whether values are factored.
