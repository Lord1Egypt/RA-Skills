# Earthwork Quantity · tufang-suanliang

Earthwork is the one quantity item that cuts across building, municipal, landscape, new-energy and water-conservancy work. The hard part is not the trade rules — it is **where the existing ground surface comes from**.

Design drawings do not provide the original topography. This skill therefore accepts only two measured sources for the existing ground: **survey points** (GNSS/RTK/total station) and **borehole collar elevations** from the geotechnical report. With neither, it outputs a missing-data list instead of a number.

## Status

**v0.15.2 triangulates 100k points in 6.5 s within 150 MB and uses a relative error bound for the in-circle test (near-duplicate points, tight clusters and kilometre-scale survey coordinates no longer open gaps), and also reads scans locally (offline OCR, results always marked degraded), reads a geotechnical report straight into borehole data, and ships four working quantity paths, a versioned clause library, one shared three-mode wall model for pits and trenches, four existing-ground tiers including a fitted trend plane, exact zero-line cut/fill splitting, a part ledger, and a reconciliation reader for third-party workbooks**: full-site surface difference (TIN / grid / trend plane / single assumed elevation), pit volumes as vertical wall / single-slope frustum / benched slope with `count` batching, cross-section method for linear works with the same wall modes plus manhole de-duplication and **above-water / underwater / dredging tiering**, and backfill in four forms. Bill quantity always uses the cushion footprint; construction quantity uses the excavated footprint, so working space never leaks into the bill. Water-conservancy unit rates still require project confirmation.

```bash
# geotechnical report -> boreholes (collar elevation, strata, groundwater); xlsx/docx/pdf/csv/txt/image
python3 scripts/volume_calc.py geotech --report report.pdf \
  --out geotech.json --points collars.json --contract contract-fragment.json

python3 scripts/survey_ingest.py points.csv --out points.json --source-type rtk
python3 scripts/earthwork_contract.py build --out contract.json \
  --project Demo --zone Zone-1 --specialty 土建 \
  --geotech geotech.json --survey points.json --area-m2 10000 \
  --crs-name "CGCS2000 3-degree zone 39" --crs-zone 39 \
  --height-system 1985国家高程 --design-ref "Vertical design JZ-03"

# quantities: site / pit / section / backfill
python3 scripts/volume_calc.py site --contract contract.json --design-flat 49.20 --with-strata --out q.json
python3 scripts/volume_calc.py pit --pits pits.json --out pit.json
python3 scripts/volume_calc.py section --sections sections.csv \
  --k 0.33 --bottom-width 2.4 --bill-width 2.0 --bottom-flat 47.6 \
  --wells wells.json --pipe-od 0.8 --bedding-thickness 0.15 --out trench.json
# sheet-pile / soil-nail vertical walls: K does not participate in the geometry
python3 scripts/volume_calc.py section --sections sections.csv --support vertical \
  --bottom-width 2.4 --bill-width 2.0 --bottom-flat 47.6 --out trench-vertical.json
python3 scripts/volume_calc.py section --sections channel.csv \
  --water-level 48.20 --water-level-source "normal water level 48.20, gauged 2026-05" \
  --muck-depth 0.6 --out channel.json
python3 scripts/volume_calc.py backfill --items backfill.json --out backfill-result.json
python3 scripts/volume_calc.py report --result backfill-result.json --out report.md

# ledger: fold all paths into one reconciliation table
python3 scripts/volume_calc.py ledger --items ledger.json \
  --out ledger-result.json --md ledger.md --xlsx ledger.xlsx

# reconcile against a third-party workbook
python3 scripts/xlsx_compare.py --xlsx earthwork.xlsx --ledger ledger-result.json \
  --out diff.json --md diff.md --xlsx-out diff.xlsx

# clause library: look up codes by standard version, never from memory
python3 scripts/volume_calc.py rules --std GB50854-2013
python3 scripts/volume_calc.py rules --item 整理绿化用地
```

The **clause library** lives in `rules/清单/`, one file per standard version (`GB50854-2013`, `GB50857-2013`, `GB50858-2013`, `GB50858-2024`, `SL328-2006`). Codes are version-specific and must not be mixed: landscape's "site clearing" is `050101010` under the 2013 standard but `050101005` under the 2024 one. `report --standard <version>` writes the chosen version and its full code table into the calculation sheet.

The reconciliation reader does three checks: it **recomputes each detail row** (depth = existing − (design − drawing height), top width = bottom + 2k·depth, top length = bottom length + 2k·depth, frustum volume) and flags geometric impossibilities such as a top length shorter than the bottom; it **cross-checks the summary sheet against the detail sheet**, catching parts whose summary multiplies a hard-coded constant instead of referencing the detail; and it **diffs each part against the ledger**, keeping near-name/different-scope pairs in a separate "needs confirmation" list rather than calling them errors. It also surfaces off-sheet top-up blocks (on-site filling) that the surplus-disposal row usually ignores.

## Precision tiers

| Tier | Condition | Error | Allowed for |
|---|---|---|---|
| A | ≥1 point per 100 m² | ±2–3% | pricing, reconciliation, settlement |
| B | 0.2–1 point per 100 m², or ≥3 georeferenced boreholes | ±5% | pricing (separate line) |
| C | 0.05–0.2 point per 100 m² | ±10–15% | scheme comparison |
| D | <0.05 point per 100 m², single assumed elevation, or fitted trend plane | >±20% | direction only, no quantity |
| insufficient | no geotech, no survey | — | missing-data list only |

D is not a worse C — it is a different kind of number. In tier C the points are sparse but still measured, so the interpolated surface still follows relief. In tier D the point spacing exceeds the relief scale, so what comes out is a trend surface. Interpolation ratio above 30% forces a downgrade. `final_quantity=true` only for tier A with all datum checks passing.

When only borehole collar elevations exist, `--existing-trend` fits a tilted plane `z = a·x + b·y + c` by least squares and writes the residual RMSE into the result (RMSE≈0 means the site is genuinely flat; >0.5 m means the relief is local and one aspect cannot represent it). Nearly collinear control points make the normal equations singular — the run stops instead of inventing an aspect. Both trend plane and single assumed elevation force tier D.

For the cross-section method the tier follows **section spacing**, not point density: ≤20 m is tier B (usable for billing), ≤50 m is tier C, beyond that tier D / estimate only. The lower of contract tier and spacing tier wins.

## Eight hard rules

1. A project using assumed elevations **must** supply the absolute elevation of ±0.000, otherwise borehole absolute elevations and the design surface cannot be subtracted (exit code 22).
2. **Slope batter and working space are excluded from the bill quantity**, and reported separately as construction quantity (see `rules/口径.json`).
3. **The batter coefficient never defaults to 0.** In the section method, a missing `--k` (and no soil-class basis) blocks with exit code 22 rather than silently assuming a vertical cut.
4. **Never give a batter coefficient to a foundation trench backfill.** It is backfilled vertically against the shoring face; `k > 0` blocks. Net width means clear distance from structure face to shoring face.
5. **Never merge above-water and underwater, and always record the water level source.** Above + below must equal total cut (closure error above 0.01% invalidates the split). A water level without `--water-level-source` blocks the formal quantity.
6. **Dredging is a subset of underwater, never an addend.** `dredging + underwater non-dredging = underwater`. Dredging counts only the part of the muck layer below water and is truncated by excavation depth.
7. **One wrong column in the geotechnical table moves the whole site by metres.** Collar elevation, layer bottoms and groundwater are read from the report table, never retyped. When the header cannot be recognised, columns are taken in the conventional order and then **checked against value domains** (easting 1e5–1e6 or 3e7–4e7, northing 1.5e6–6.5e6, elevation −500–9000); a mismatch blocks with exit code 22.
8. **OCR is a data-entry aid, never a substitute for the source table.** Scans and photos go through a local offline OCR backend (`--ocr auto` by default, swappable via `TUFANG_OCR_CMD`); scanned PDFs have their page bitmaps extracted directly instead of going through a 72 dpi system render, which turns Chinese tables into gibberish. Every OCR result is flagged `ocr_degraded=true`, `ok=false`, `from_ocr=true` per hole, and is re-checked against the same value domains — the classic OCR error is a dropped decimal point (1.20 → 120), and the value still looks plausible.
9. **Missing layer bottoms are either derived or guessed, never mixed.** A known bottom plus thickness in the layer below derives the current bottom exactly; the last layer falls back to borehole depth, also exact; only a run of bottomless layers at the borehole end is split evenly, flagged `estimated=true` and excluded from the class mean thickness; a gap in the middle with no thickness below is reported as missing rather than back-filled from the layer below.

## Backfill: three quantities that must not be mixed

| Quantity | Meaning | Used for |
|---|---|---|
| Compacted (夯实后) | design dimension, bill quantity | pricing, reconciliation |
| Natural (天然密实) | ×1.15 from compacted | soil borrowing, self-balance |
| Loose (虚方) | ×1.30 from natural | haulage and loading |

Purchased materials (graded gravel, planting soil) are **not** counted against excavation — they carry their own purchase volume as solid volume × (1 + loss) and appear as a separate line. Treating them as self-balanced soil hides both the purchase cost and the surplus disposal.

## Dependencies

`cad-file-reader` ≥0.41.0 (sole drawing reader), `lis-skill-bus` ≥0.1.11, Python ≥3.10 with no third-party packages.

## Boundary

Planning-grade quantities. Not a substitute for detailing, labour settlement or final measurement. Missing strata, batter or working-space basis always goes to the missing list — never filled with defaults.

License: CC-BY-NC-SA-4.0
