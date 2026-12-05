# Extending astro-hunt to other missions, instruments and searches

The stages in SKILL.md carry over to any time-domain search: choose a blind spot, search at scale, triage systematics, vet, check novelty, then share behind a human gate. What changes per instrument is the data access, the systematics, the localisation method and the reporting channel. Add one reference file per module and register it in the SKILL.md module table.

## Module template: `references/<mission>.md`
1. **Products and access:** URLs or APIs, file naming, bulk lists, cutout services, rate limits and etiquette.
2. **Units and columns:** flux columns, quality flags, time system (and how to convert it to UTC/BJD).
3. **Known systematics:** their timescales and signatures, for example orbit-phase effects, CCD artefacts, seasonal gaps, cosmic rays, saturation.
4. **What the official pipeline already searches.** Hunt in what it skips.
5. **Localisation:** pixel scale, difference imaging or PRF tools, and the confusion radius.
6. **Novelty catalogs** for the phenomena that module targets.
7. **Reporting channel and its rules:** who may submit, and whether a paper is required.
8. **Smoke test:** a known object the module must recover, with its expected numbers.

New scripts go in `scripts/` with a usage docstring, explicit path arguments, and `-I`-safe imports. Test every new script against its smoke-test object before writing the reference file.

## Candidate modules (not implemented yet)

| Module | Data | Good blind spots | Report to |
|---|---|---|---|
| Kepler / K2 | MAST (LC/SC, TPF), KOI and K2 candidate tables | Single transits in K2 campaigns; long-period KOIs with few transits | ExoFOP-K2, papers |
| Gaia DR3/DR4 | Epoch photometry and astrometry, NSS orbits, variability tables | Astrometric companions; EBs missed by TESS | Papers, VSX |
| ZTF | IRSA light curves and alerts | Long-period dippers; young stellar objects; slow transients | TNS (transients), VSX |
| ASAS-SN / ATLAS | Sky Patrol and forced photometry | Bright long-timescale dimming events (Boyajian-like) | VSX, ATel/TNS |
| NEOWISE / WISE | Infrared light curves | Dust events, YSO variability | Papers |
| Solar-system searches | Survey images (e.g. ZTF, archival plates) | Unknown moving objects | Minor Planet Center (strict format and confirmation rules) |

## Cross-cutting upgrades worth doing
- A unified `fetch_lc` layer per mission, each returning (time, flux, error, quality, background, centroid) in one schema, so that `hunt.py`-style searches are mission-agnostic.
- Port the hot loops (detrending, box search, BLS) to the Rust engine for every mission, following `scripts/multihunt-rs`.
- A shared candidate-dossier template (claim, evidence, tests, caveats, predictions, provenance) used by every module.
