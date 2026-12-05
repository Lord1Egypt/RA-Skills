# Vetting checklist

A candidate is reported only after every item is checked. Each item either passes or becomes an explicit caveat. Record the outcome, the tool used and the numbers.

## Contents
1. Data-level checks
2. Shape and photometric tests
3. Period: repeats, gaps, aliases
4. Where is the signal coming from?
5. The star
6. Verdict categories

## 1. Data level
- [ ] The event is not on a segment edge, a QUALITY-flagged cadence, or a systematic-time bin for its camera/CCD.
- [ ] The background (SAP_BKG) is flat through the event, and centroids show no jump other than the one expected from dilution.
- [ ] `ensemble.py`: quiet stars on the same CCD do not dip at the same time.
- [ ] The event appears in more than one product or aperture: PDCSAP and SAP; QLP and your own TESScut photometry; several apertures in `tesscut_phot.py`. The depth must not depend on the aperture.

## 2. Shape and photometry
- [ ] **Flat-bottomed (U/box) or V?** Fit `transit_fit.py` (batman) and scan χ² against impact parameter b. If b ≈ 1 (grazing) wins clearly, favour an EB. Under white noise, a Δχ² ≈ 78 preference for V was real but not decisive.
- [ ] **Stellar density:** the ρ★ implied by the fit should agree with the TIC/Gaia density. A strong mismatch points to a blend or the wrong host.
- [ ] **Odd/even depths** within errors (`fold.py`). Use the same data product for both sets: mixing FFI and 2-min data produced a fake 3σ odd/even difference.
- [ ] **Secondary eclipse at phase 0.5**, *and a scan of all phases*. Eccentric EBs put the secondary anywhere: one planet impostor had a 1.3–2.4 ppt secondary at phase 0.308 in all 6 sectors.
- [ ] **Radius plausibility:** Rp > ~2 R_J (after dilution correction) indicates a stellar companion.

## 3. Period
- [ ] `multisector.py` / `followup_qlp.py`: find every sector covering the star and confirm repeats at the predicted times. A missing transit in good data **forbids** that period. A gap only leaves it unconstrained.
- [ ] Single events: derive the minimum allowed period from the coverage (`followup_qlp.py` prints it) and the circular-orbit period from T14 and ρ★.
- [ ] `aliases.py`: when transits are separated by Δ, test every P = Δ/n against the coverage. A catalog period built from two transits years apart (for example 722 d) can be an alias of a 28.9-d period: 722 = 25 × 28.9.
- [ ] Also test half the period: compare the depth at phase 0.5 with the expected depth.

## 4. Localisation and contamination
- [ ] **Difference image** (in-transit minus out-of-transit): `tpf_diff.py` for SPOC TPFs, or `tesscut_phot.py` for FFIs. Report the offset from the target in arcsec, its error and the peak SNR. TESS pixels are 21″. An offset well under a pixel and consistent with the target is "on target", not "proven host".
- [ ] **Close pairs** (< 2 pixels): `tpf_diff.py` fits a Gaussian-PRF model at each listed Gaia position, with free amplitudes and a free-position fit. Report Δχ² per source and per sector. A consistent preference in every sector matters more than one large Δχ².
- [ ] **Dilution:** use CROWDSAP, the TIC contamination ratio, and Gaia DR3 sources within ~60″. For each neighbour, compute the eclipse depth it would need to produce the signal (δ_obs / flux fraction). If that exceeds 100 %, the neighbour is excluded.
- [ ] **Background EB check:** a neighbour EB 19″ away produced a convincing "planet" on the target.

## 5. The star
- [ ] Match the **Gaia DR3 source by the TIC `GAIA` source_id**, never by nearest neighbour. A nearest-neighbour query once returned a source 13.6″ away when the true match was at 0.2″.
- [ ] `astrometric_excess_noise_sig` (or RUWE where available) much greater than 2 indicates an unresolved binary. One EB host had a value of 5312, so its parallax and TIC radius were unreliable.
- [ ] Check known variability: VSX, the Gaia DR3 variability tables (eclipsing_binary, vari_classifier), Prša+22, and SIMBAD (Harvard mirror). A "ROT" classification can hide an EB.
- [ ] Giant, subgiant or dwarf? Check the TIC radius against the Gaia parallax and photometry. Planet radii scale with R★.

## 6. Verdicts

| Verdict | Criteria | Action |
|---|---|---|
| False positive | Fails any item decisively | Log the reason. False positives calibrate the next hunt |
| Known, nothing new | Already in TOI/CTOI/ExoFOP with the same solution | Note it and move on |
| Known, new information | New transits, corrected period, TTVs, depth change | Write a verification note and offer it to the community (human gate) |
| Single-transit event | Real and on target but has no period | Record the P lower limit and archive it; do not oversell |
| Candidate | Periodic, on target, all tests passed or caveated | Dossier, two-agent verification, predictions, human decision |
