# Design approaches, accidental cases and safety phases

The factor values below are the recommended values of EN 1997-1:2004 Annex A. National annexes, later editions of Eurocode 7 and project design bases can differ: always take the factors from the user's design basis and say which you used.

## Eurocode 7 Design Approach 1 in a finite element model

DA1 checks two combinations:

| | DA1 Combination 1 (A1 + M1 + R1) | DA1 Combination 2 (A2 + M2 + R1) |
|---|---|---|
| Permanent action, unfavourable | 1.35 | 1.0 |
| Permanent action, favourable | 1.0 | 1.0 |
| Variable action, unfavourable | 1.5 | 1.3 |
| Variable action, favourable | 0 | 0 |
| tan φ' | 1.0 | 1.25 |
| c' | 1.0 | 1.25 |
| c_u (s_u) | 1.0 | 1.4 |
| Unit weight | 1.0 | 1.0 |

- **C2** is done in PLAXIS by reducing soil strengths (material factors through factor labels and material links) and factoring variable loads (1.3).
- **C1** cannot factor permanent actions inside the model (soil weight is both action and resistance). The common practice, often written **DA1-C1\***, is to factor the **effects**: run with unfactored permanent loads and variable loads factored by 1.5 / 1.35 = 1.11, then multiply the resulting wall moments, shears and strut forces by 1.35. When you report C1* results, always say whether the 1.35 has been applied.
- Results used for serviceability (displacements) come from an unfactored (SLS) analysis, usually without a design approach.

## Setting up design approaches in PLAXIS

1. **Create the design approach** if it does not exist: `run_command(command="designapproach", arguments=["DA1-C2"])` (the argument is its identification). `factor_links()` lists existing approaches with their load and material factor tables.
2. **Set the factors.** Each approach has a load factor table and a material factor table; each row has a label, a description and a factor. Read the rows first (`factor_links(design_approach=...)` or `inspect("DesignApproach_2.MaterialFactorTable")`) and use each row's description to know what the label means; do not assume the label order. Set a factor with `set_values` on the row (e.g. path `"DesignApproach_2.MaterialFactorTable[1]"`, property `"Factor"`). New tables can read "not set" until a factor is given.
3. **Link soil parameters to material factor labels** with `factor_links(design_approach, set={"label": ..., "materials": "all_soils" or [names], "parameters": [...], "dry_run": true})`, then again with `"dry_run": false`. Typical links: drained strength `phi` and `cRef` (and `cInc`) to the c'/tan φ' label; undrained strength `sURef` (and `sUInc`) to the s_u label. PLAXIS applies the φ factor to tan φ'. Parameters that a soil model does not have are skipped: report them.
4. **PLAXIS cannot report material links.** `factor_links` shows only links made through this server (recorded in the project, so save it); links made by hand in PLAXIS's Design approaches window are invisible to scripting, and linking twice is accepted silently. A link can only be removed in PLAXIS's window. If links may have been made by hand, ask the user to confirm them there.
5. **Label the loads.** Each load that a factor should act on needs a `LoadFactorLabel` in every phase where factoring applies: `set_values` with `{"path": "LineLoad_1_1", "property": "LoadFactorLabel", "value": {"ref": "LoadFactorLabel_3"}, "phase": ...}`. A null/none label means the load is not factored.
6. **Assign the approach to phases**: `set_values` with `{"path": "Phase_n", "property": "DesignApproach", "value": {"ref": "DesignApproach_2"}}`. A phase without a design approach runs unfactored (right for the initial phase and serviceability phases).
7. **Check before calculating**: `check_model(check="design_approach")` lists each approach's factors, which phases use one, phases without one, whether factors above 1 have recorded material links, a model that looks like a C2 case without reduced strengths, and active loads without a load factor label in factored phases. Show its warnings to the user.
8. **Check after calculating**: compare a factored phase's wall moment with the same phase unfactored (or with C1). Identical values mean the factors were not applied.

## Ways to organise factored analyses

Both are used; agree with the user which one:

- **Separate models per case** (e.g. SLS, C1*, C2 as separate files): the whole construction sequence runs with the case's design approach. Save a copy under the case's name before changing it.
- **Factored branch phases**: run the construction sequence unfactored and add a factored phase as a child of each stage to be checked (do not continue construction from a factored phase). Keeps one model, but more phases.

When deriving one case from another (e.g. a C2 model from a calculated C1* model), save a copy first, delete phases that do not belong to the new case with `delete_phase` (leaves first), change the design approach on the phases, set links and factors, remesh only if geometry changed, check and recalculate.

## Accidental cases: support failure

Credible accidental situations for strutted or anchored excavations include the loss of one strut, or of a whole support level. They are usually branches from the main sequence:

- **One level (or one support) lost**: a child of the stage being checked, in which only the failed support is deactivated. Check that exactly one difference exists against the parent (`compare_phases`).
- **Pore pressures**: nothing is excavated in the branch, so "Use pressures from previous phase" is usual.
- **Which stages**: typically the stages where the support is most loaded or the consequences are worst (deepest excavation below it, before it is replaced by permanent works). Draw up the list of cases and confirm it with the engineer before building.
- **Single strut in a row failing**: in plane strain one strut represents a row. A common simplification is to model the neighbouring struts taking the load as a strut of reduced stiffness per metre (as if at a larger spacing, e.g. EA divided by the spacing ratio) in a branch, possibly preceded by a partial-release phase (a small `Deform.Loading.SumMstage`). These are engineering choices: confirm the method and values with the engineer. A phase calculated deliberately to a small SumMstage ends "stopped" by design; report it as such, not as a failure.
- **Factors**: accidental design situations often use partial factors of 1.0 on actions; follow the user's design basis on which design approach (if any) applies.
- Branch phases from an uncalculated parent are skipped by `calculate` with `parent_check="strict"`; calculate the parent first (or in the same run).

## Safety (strength reduction) phases

- A safety phase (`DeformCalcType = "Safety"`) reduces `tan φ'` and `c'` (and s_u) step by step until failure; the reached `SumMsf` is the factor of safety.
- Make it a child of the stage to be checked; never continue construction from a safety phase.
- Do not also apply a design approach with material factors to a safety phase (that would double-factor); check with the user.
- Arc-length control is normally on. The default number of steps may not reach a clear failure plateau: plot `get_curve(x="Soil.Utot", y="SumMsf", phases=[...], coords=[x, y])` at a point in the failing zone and check that SumMsf levels off while displacements grow. If it is still rising at the last step, increase `Deform.MaxSteps` (with default iteration parameters switched off first) and rerun.
- Structural elements are not reduced; their capacity must be checked separately. Report the reached SumMsf and, if asked, the mechanism (incremental displacements in Output).
- `Deform.ResetDisplacementsToZero` is commonly set true so the failure mechanism is visible in the displacements.
