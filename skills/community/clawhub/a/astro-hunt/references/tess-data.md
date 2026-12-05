# TESS data: products, access, quirks

## Contents
1. Products and when to use each
2. Access patterns (URLs, bulk lists, cutouts)
3. Time, cadence, sectors
4. Quirks that create fake signals

## 1. Products

| Product | Stars/sector | Cadence | File name pattern | Use for |
|---|---|---|---|---|
| SPOC 2-min LC | ~10–20k (proposal targets) | 120 s (20 s for some) | `tess<date>-s00NN-<TIC16>-<id>-s_lc.fits` | Best photometry; PDCSAP_FLUX (crowding/systematics-corrected), SAP_FLUX, SAP_BKG, MOM_CENTR1/2, QUALITY; header CROWDSAP, FLFRCSAP |
| SPOC TPF | same | same | `..._tp.fits` | Difference imaging and centroids (`tpf_diff.py`) |
| TESS-SPOC FFI LC (HLSP) | ~100–200k | FFI cadence | `hlsp_tess-spoc_tess_phot_<TIC16>-s00NN_tess_v1_lc.fits` | Older sectors / stars without 2-min data |
| QLP FFI LC (HLSP) | 0.4–1.2 M (to T≈13.5) | FFI cadence | `hlsp_qlp_tess_ffi_s00NN-<TIC16>_tess_v01_llc.fits` | Large blind hunts; SAP_FLUX, KSPSAP_FLUX, SYS_RM_FLUX (newer sectors), SAP_BKG, SAP_X/SAP_Y |
| TESScut | any sky position | FFI cadence | `tess-s00NN-<cam>-<ccd>_<ra>_<dec>_<w>x<h>_astrocut.fits` | Own photometry and difference images where no TPF exists (`tesscut_phot.py`) |
| SPOC DV / TCE stats | all 2-min targets | — | `*_dvr-tcestats.csv` | What the pipeline already flagged (`fetch_catalogs.py`) |

`<TIC16>` is the TIC ID zero-padded to 16 digits. Prefer 2-min SPOC over TESS-SPOC over QLP for the same sector. Never mix products when comparing depths, because dilution differs (see section 4).

## 2. Access

- **2-min bulk list per sector:** `https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_<N>_lc.sh`. `hunt.py` consumes it directly.
- **QLP target list:** `https://archive.stsci.edu/hlsps/qlp/target_lists/s00NN.csv`, with columns `#TIC_ID,RA,DEC`.
- **QLP file URL:** split the 16-digit TIC into four 4-digit groups:
  `https://archive.stsci.edu/hlsps/qlp/s00NN/aaaa/bbbb/cccc/dddd/hlsp_qlp_tess_ffi_s00NN-<TIC16>_tess_v01_llc.fits` (`qlp_hunt.qlp_url`). A 404 means the star was not processed in that sector.
- **All sectors and products for one star:** `astroquery.mast.Observations` (`multisector.py` downloads them to `<out>/raw/`).
- **Which sectors cover a position, past and future:** `tess-point` (`tess_stars2px_function_entry(tic, ra, dec)`).
- **TESScut:** `astroquery.mast.Tesscut.download_cutouts(coordinates=..., size=15, sector=N)`.
- **Etiquette:** stream large surveys. Download a file, analyse it, delete it, and keep only binned series for interesting stars. Use 8–12 parallel downloads at most, and back off on 429/5xx.
- **New sectors:** SPOC 2-min data appears on MAST a few weeks after a sector ends. QLP lags further behind and can be several sectors behind SPOC. Poll the bulk-script URL for HTTP 200.

## 3. Time, cadence, sectors

- `TIME` is **BTJD = BJD_TDB − 2457000**. Both are barycentric. Converting to UTC requires removing the barycentric light-travel time, which can be up to ±8.3 min (`predict_transits.py` does this).
- FFI cadence: 30 min (S1–26), 10 min (S27–55), 200 s (S56+). For a 2–8 h transit, binning 2-min data to 10 min loses nothing.
- A sector lasts ~27.4 d: two orbits separated by a ~1 d downlink gap. In the extended missions, sectors can be split into more segments.
- Single transits with P > ~14 d are invisible to the official TPS search, which needs ≥2 transits in the searched data. That gap is the cheapest place to find new long-period candidates.

## 4. Quirks that create fake signals

- **Scattered light:** Earth and Moon light at orbit starts and in some cameras produces ramps and dips across many stars at once. In QLP S105 the first ~2.5 d and BTJD 4223.0–4224.3 dominated every lane.
- **Segment edges and momentum dumps:** dips right before or after a gap are suspect. Trim ~0.35 d around gaps longer than 0.2 d before a BLS search.
- **Camera- or CCD-wide glitches:** many stars dip at the same time. Count events per cam/ccd per 0.05 d and mask hot bins (`qlp_rank.py`, `ensemble.py`).
- **CROWDSAP updates:** SPOC changes its crowding correction between data releases. In one case CROWDSAP moved from 0.23 to 0.999 and an EB's PDCSAP depth "dropped" from 7.5 % to 3 % while the SAP depth stayed at 3.9 %. Before claiming any change in depth, compare SAP flux and the header values.
- **Mixed products:** KSPSAP/QLP depths in old 30-min FFIs come out shallower than in 2-min PDCSAP because of dilution and different detrending. An odd/even test that mixes products produced a fake 3σ difference for a real candidate.
- **Off-silicon sectors:** a star can be "observed" (it has a TESScut cutout) but fall off the active CCD, giving zero flux. Check before counting a "missed transit".
- **QUALITY flags:** drop any cadence with QUALITY ≠ 0 before searching. Revisit flagged cadences only by hand when a transit falls on them.
- **Giants and spotted dwarfs:** granulation (R > 5 R☉) and rotational minima look like long dips. Reject long-lane events whose duration is comparable to P_rot/4.
