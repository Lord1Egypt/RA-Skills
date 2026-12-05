# Search at scale and triage

## Contents
1. Choosing what to hunt
2. Search engines in this skill
3. Triage: from thousands of events to a dozen
4. Real yields (calibrate expectations)
5. Running long jobs

## 1. Choosing what to hunt

Hunt where the official pipelines are blind:

| Gap | Why it is open | Lane |
|---|---|---|
| Single transits (P ≳ 14 d) | SPOC/TPS and QLP periodic searches need ≥2 transits | `hunt.py` / `qlp_hunt.py` single-event box search |
| Old TOIs re-observed years later | The catalog period can be an alias of two widely separated transits | Re-fold new sectors on known TOIs (`multihunt-rs`, `verify_ttv.py`) |
| FFI-only stars | ~1 M stars per sector are never in 2-min data | `qlp_hunt.py` |
| Non-periodic or odd shapes | Transit filters discard them | `rarezas.py` lanes: asym, cluster/dipper, long, bump |
| Known EBs over many years | Apsidal motion, eclipse-depth changes, third bodies | `eb_times.py`; compare SAP depths, not PDCSAP |

## 2. Search engines

- **`hunt.py` (one sector, SPOC 2-min).** Reads the bulk curl script. For each star it bins to 10 min, splits segments at gaps > 0.5 d, detrends with a 1.5-d sliding median, runs a box search over durations of 1–12 h with MAD noise and red-noise SNR, and records per-event background and centroid diagnostics plus a coarse BLS. It keeps the binned `.npz` and deletes the FITS. Output: `<out>/results.jsonl` and `<out>/binned/`. Runs ~13k stars per sector in under 1 h on 8 cores.
- **`qlp_hunt.py` (one sector, QLP FFI, streaming).** Runs the same analysis plus `rarezas.analyze()` on `SYS_RM_FLUX` (falls back to KSPSAP/SAP), using SAP_X/SAP_Y as centroids and a coarse 2500-period BLS. Throughput was ~21 stars/s with 12 workers, and the output is ~1.4 kB/star (567 MB for 399k stars). It is resumable. Set `QLP_KEEP=0` unless you have disk to spare.
- **`multihunt-rs` (multi-sector BLS, Rust).** Reads `$ASTRO_HUNT_HOME/results/sNNN/{results.jsonl,binned/*.npz}` written by `hunt.py`, stitches every sector of each star, and sterilises the series before the BLS:
  - trims 0.35 d around gaps > 0.2 d;
  - masks cadences with background z > 4.5;
  - masks camera-wide glitch times.
  Modes: `--mode long` (7.5–45 d), `mid` (1.2–8.5 d), `short` (0.5–1.3 d), `usp` (0.2–0.56 d). Flags: `--unknown-only`, `--include-single`, `--workers N`. Set `MULTIHUNT_SECTORS=106,107,108` to restrict the sectors. Output goes to `results/multihunt/{hits,clean,unknown}_<mode>`. Build it with `cargo build --release` in `scripts/multihunt-rs`.
- **BLS gotcha:** `astropy` `BoxLeastSquares` without `dy` returns meaningless SNRs. Always pass `dy = MAD(residuals)`.

## 3. Triage

Apply the cuts in this order. Each one removes a class of impostor.

1. **Known objects:** flag TOI, CTOI, TCE and Prša+22 EBs (`vet.py`, `qlp_rank.py`). Flag, do not delete: known objects can still hide new information.
2. **Systematic times:** histogram events per camera/CCD in 0.05-d bins. Mask bins whose count exceeds max(5, 4 × median, 0.004 × N_stars). Also mask the first ~2.5 d of each orbit when scattered light is visible.
3. **Segment edges:** reject events within ~0.25 d of a gap edge.
4. **Background and centroid:** reject events where background or centroid deviates by more than 3σ at the event time.
5. **Star type:** reject R > 5 R☉ (giants), TIC contamination ratio > ~2 (crowd < 0.3–0.35), and depths over 50 % (bad photometry).
6. **Event uniqueness:** for single events, the strongest event should beat the next one by a factor of 1.6 or more in SNR. For long dips on dwarfs, check rotation first.
7. **Ensemble:** `ensemble.py` median-stacks quiet stars on the same CCD around the event time. If the stack dips too, the event is a systematic.
8. **Look at it:** `qlp_sheet.py` / vet plots. Show the full light curve, a ±1.2-d zoom, background and both centroids. No number replaces looking at the light curve.

`relaxed.py` keeps SNR 7–10 single events, but only to look for archival repeats. They are never candidates by themselves.

## 4. Real yields (QLP sector 105, 399,217 stars)

| Lane | Ranked | Inspected | Survivors |
|---|---|---|---|
| single | 602 | 79 | 1 on-target single transit (probably a grazing EB) + 2 uncatalogued eccentric EBs + 1 probable EB already on ExoFOP |
| dipper | 70 | 28 | 0: all were periodic EBs |
| long | 199 | 24 | 0: rotation minima, scattered-light ramps, segment offsets |
| asym | 313 | 24 | 0: orbit-2 systematics, plus 2 obvious short-period EBs |

On SPOC 2-min sectors 106–108 (~37k light curves), one genuinely new planet candidate survived. Expect yields of this order and be suspicious of anything better.

## 5. Running long jobs

- Launch multi-hour runs as supervised background jobs that notify on exit. If the agent's network credentials are injected per call (for example by an egress proxy), processes detached with `&` or `nohup` lose them and fail with mass proxy errors.
- Offload heavy runs to an idle machine at lowest priority: nice 19, idle I/O class, CPU weight idle, a memory cap, and tmpfs for temporaries. Afterwards, copy results back, verify line counts on both sides, and shut the machine down only if the owner asked.
- Watch disk space before each sector (stop below ~5 GB free). The scripts never delete earlier results.
- A daily "radar" job can check whether a new sector is on MAST (HTTP 200 on the bulk script), run hunt → vet, and alert only when something survives or a prediction is confirmed or refuted.
