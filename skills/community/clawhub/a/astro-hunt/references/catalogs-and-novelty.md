# Catalogs, cross-matches and "is it new?"

## Levels of novelty (check them in this order)
1. **TESS project lists:** TOI, CTOI and SPOC TCEs from every single- and multi-sector run. Run `fetch_catalogs.py` and then grep by TIC.
2. **EB and variable catalogs:** Prša+22 TESS EBs (VizieR `J/ApJS/258/16/tess-ebs`), AAVSO VSX, the Gaia DR3 `vari_eclipsing_binary` / `vari_classifier_result` / `nss_two_body_orbit` tables, and SIMBAD object types.
3. **ExoFOP target page:** files, observing notes, ground follow-up and planet parameters uploaded by other users (`exofop_target.py`). Uploads there often never reach any table. Other people's first reports of single transits and periods appear there.
4. **Literature:** NASA ADS full-text search on every alias (TIC, Gaia DR3, 2MASS, HD, TYC, UCAC4). Also search the NASA Exoplanet Archive and Planet Hunters TESS posts.
5. **Follow-up already under way:** time-series, imaging and spectroscopy counts on ExoFOP. TFOP working groups may already track a corrected ephemeris without updating the public TOI period.

Only something that is absent from all five levels may be called "uncatalogued". "No TOI" alone proves nothing.

## Cross-match rules
- Get the Gaia DR3 counterpart from the TIC `GAIA` column (`astroquery.mast.Catalogs.query_criteria(catalog="Tic", ID=tic)`). Then fetch that exact `source_id` from a Gaia cone (`Catalogs.query_region(coord, radius=30*u.arcsec, catalog="Gaia", version=3)`), matching on `source_id`. A plain nearest-neighbour query can return the wrong star.
- The MAST Gaia mirror has no `ruwe` column. Use `astrometric_excess_noise_sig` there, or query RUWE from the ESA archive when it is available.
- Neighbours: list every Gaia source within 60″ with ΔG < 8 mag. A difference image cannot exclude a source closer than ~0.3 pixel (~6″) without PRF fitting.

## Service failures and fallbacks
| Service | Failure seen | Fallback |
|---|---|---|
| CDS (SIMBAD/VizieR Strasbourg) | 404s and timeouts for hours | `simbad.harvard.edu`, `vizier.cfa.harvard.edu` (set `Vizier.VIZIER_SERVER`) |
| ESA Gaia TAP | HTTP 429 "maximum number of jobs in queue (50)" for anonymous users | MAST `Catalogs` (Gaia DR3), retry later, or log in |
| VizieR CfA | timeouts on large cones | MAST Catalogs; smaller radius |
| VizieR Prša+22 | empty or default columns | table `J/ApJS/258/16/tess-ebs` with `columns=["**"]`, `row_limit=-1` |
| ExoFOP | slow or empty JSON response | retry with a 60-s timeout; the JSON endpoint is `target.php?id=<TIC>&json` |

## Real novelty traps
- HD 11506: two transits 2149 d apart looked new, but another user had already reported them on ExoFOP (only as files) a few weeks earlier.
- TOI-4706.01: the true period was recoverable from new sectors, but ground follow-up on ExoFOP showed the TFOP working group already used it internally.
- TOI-1892: the catalog period linked a shallow dip from one sector to a real transit from another. New sectors gave the true period. Check that every transit in a catalog solution has the same depth and duration.
- A "depth change" in a known EB came from a CROWDSAP pipeline update, not from the star.
