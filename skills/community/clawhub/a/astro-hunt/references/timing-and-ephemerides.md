# Timing, TTVs, ephemerides and predictions

## Per-transit mid-times
- Use one **common shape** for every transit: a trapezoid (`verify_ttv.py`) or a batman model with fixed shape (`ttv_ephem.py`). Fit only the mid-time, plus a depth scale and a local quadratic baseline in a window of about ±0.9 d.
- Take each error as the larger of:
  - the Δχ² = 1 interval inflated by the red-noise factor β (time-averaged residual RMS compared with the white-noise expectation);
  - the scatter of a prayer-bead (cyclic residual permutation) analysis.
  White-noise errors alone are 1.5–3× too small for 400 ppm transits.
- Compare PDCSAP with SAP times. A disagreement of more than 1σ points to detrending or blending trouble.
- If two signals overlap in time (for example a second periodic dip landing inside a transit), fit them jointly. A single-planet fit can shift tc by tens of minutes and inflate the depth by ~40 %.

## Testing linearity
- Fit T(n) = T0 + nP with weights 1/σ². Report χ²/dof and each O−C in minutes and in σ.
- χ² ≫ dof means either TTVs or underestimated errors. Before claiming TTVs, check β, the prayer-bead errors, SAP against PDCSAP, overlapping signals and contamination. Two agents fitting independently got χ² = 91 and 143 for 4 dof; the difference came from deblending choices. Both rejected a linear ephemeris.
- Running `verify_ttv.py ... <block_epoch_min>` fits P using only the recent block and back-predicts the old epochs. If those land hours away from the observed ones, the catalog period is an alias or TTVs are present.

## Cycle-count ambiguity
With sparse epochs, P is known only up to Δ/n. Enumerate n with `aliases.py` and reject every candidate period that predicts a transit inside good data where none is seen. Report every period that survives, not only the most convenient one.

## Eclipsing-binary timing
- `eb_times.py` fits Gaussian dips to the primary (A) and secondary (B) eclipses and gives separate A and B ephemerides. A drift in the A→B interval indicates apsidal motion or a third body. Treat a drift as tentative below 5σ.
- Eccentricity from the secondary phase φ₂ (measured from the primary): e cos ω ≈ (π/2)(φ₂ − 0.5).
- Gaps can fake changes. One EB looked as if it had stopped eclipsing because a whole sector caught only secondaries and the primaries of another sector fell inside a data gap.

## Predictions for observers
- Use `predict_transits.py`. Its inputs are T0 (BJD_TDB), P, their errors, T14, the RA/Dec, and an optional `--ttv-rms-min`.
- Propagate σ(n) = √(σ_T0² + n²σ_P² + σ_TTV²) and publish windows of at least ±2σ. When TTVs are present, use windows of at least ±2 h regardless of the formal error.
- Always convert BJD_TDB to UTC by removing the barycentric light-travel time, which can be as large as ±8.3 min. A first public prediction of ours was 4 min late for exactly this reason.
- Report observability per site as the fraction of T14 with target altitude > 25° and Sun < −12°, and say whether it covers ingress, mid-transit or egress. A partial transit that contains ingress or egress is still useful for timing.
- State the depth and the brightness: a 400–500 ppm transit on a T ≈ 9 star needs a ~1-m telescope with careful systematics control. Several-ppt transits are within reach of amateurs.
