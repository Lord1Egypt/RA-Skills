# Case studies (calibration set)

Real outcomes of the first hunt (Nov–Dec 2026, TESS sectors 3–108). Read them before trusting a first result. Each entry names the trap.

## Contents
1. TIC 65344135.01: new long-period candidate
2. TOI-4298.01: catalog period alias plus TTVs
3. TIC 141786309.01: single-transit CTOI turned periodic, probably stellar
4. QLP sector 105 blind survey
5. Eccentric EBs that impersonate planets or "fading"
6. False positives and novelty failures
7. Operational lessons

## 1. TIC 65344135.01: candidate, P = 36.878 d
- **Found by** the single-event lane in S106, then repeats were located in S3, S30, S97 (×2) and S108: 6 transits over 2018–2026.
- **Signal:** ~6000 ppm after crowding correction, T14 = 5.96 h, b ≈ 0.68, Rp ≈ 8.3 R⊕. No secondary eclipse; ρ★ consistent with the TIC.
- **Host ambiguity:** a co-moving companion lies 5.9″ away (TIC 65344134, under one TESS pixel). SPOC difference images favour TIC 65344135 at ~3σ. Seeing-limited ground photometry is needed to settle it.
- **Independent re-discovery:** the multi-sector Rust BLS ranks the pair first among 4402 uncatalogued stars. With only two in-window transits it reports P/2 = 18.44 d, and the archival sectors resolve that alias.
- **Traps:**
  - Odd/even mixed KSPSAP FFI depths (S3/S30) with 2-min PDCSAP and showed a fake difference.
  - The first public UTC prediction omitted the barycentric correction and was 4 min late.
- **Outcome:** a CTOI was impossible without a paper, so the analysis went to ExoFOP as files and an observing note, with a public GitHub dossier as the timestamp.

## 2. TOI-4298.01 (HD 14989): catalog P = 722 d is an alias of 28.896 d
- **Origin of the error:** two transits (S3, S30) gave the TOI period of 722.26 d.
- **New data:** four consecutive transits in S104–S107, 28.89 d apart, with the same depth (~460 ppm) and duration (~7.8 h). Since 722.26 = 25 × 28.89, the old transits are epochs 0 and 25.
- **Timing:** the linear ephemeris is rejected with χ² = 91 (OpenClaw, trapezoid template) and χ² = 143 (Antigravity, deblended) for 4 dof. O−C: +95, −110, +18, −2, +19, −20 min. Half the period is excluded.
- **Complication:** a second 9.995-d, ~270 ppm signal overlaps the S107 transit. The PRF fit prefers a 5.7″ background star in 6/6 sectors, so it is probably a blended EB, not a second planet. The joint fit restores the S107 depth.
- **Lesson:** re-observed old TOIs are a rich vein. Two agents with different code agreeing on the period and the TTVs was the bar for going public.

## 3. TIC 141786309.01: single → periodic
- **Data:** a single-transit CTOI from the literature. Seven transits in S7, S34 (×2), S61, S88 (×2) and S108 give P = 16.5456282 d.
- **Vetting:** odd/even consistent, no secondary eclipse, source within ~6″. But the shape is V and Rp > 2 R_J, so it is probably a stellar companion.
- **Lesson:** solving a period is a contribution even when the answer is "probably not a planet".

## 4. QLP sector 105: 399,217 stars, nothing better than item 1
- The yields per lane are in `search-and-triage.md`.
- **Best new object:** an on-target single transit on TIC 146636358 (F/G dwarf). Properties:
  - 5.3–7 ppt deep, depth independent of aperture;
  - difference image 1.2″ from the target;
  - P ≥ 23.65 d from coverage;
  - the grazing fit is preferred by Δχ² ≈ 78, so it is probably a grazing EB.
  It was archived, not published.
- **Traps:**
  - Scattered light at the start of the sector and the post-gap window dominated every lane until masked.
  - A Gaia nearest-neighbour query put the "closest source" at 13.6″; the source_id match was 0.2″.

## 5. Eccentric EBs
- **TIC 224281959:** 12–15 ppt flat-ish primaries every 10.165 d with no odd/even difference and no secondary at phase 0.5, which looks like a planet. A 1.3–2.4 ppt secondary sits at **phase 0.308** in all six sectors, so it is a K dwarf with a late-M companion. Gaia astrometric_excess_noise_sig = 5312.
- **TIC 441352223:** this EB appeared to stop eclipsing. In fact, S105 caught only secondaries, and both eclipses of another sector fell in a data gap. P = 15.254 d, e cos ω ≈ −0.55.
- **TIC 178153666:** an eccentric EB classified as ROT in VSX and Gaia. The interval between primary and secondary eclipses shortened by 32 min in 7.7 years (3.6–7.4σ depending on the error treatment), which hints at apsidal motion. Treat it as tentative.

## 6. False positives and novelty failures
- **TIC 302384263:** the EB depth "dropped" from 7.5 % to 3 % between 2020 and 2026. Cause: the SPOC CROWDSAP value changed from 0.23 to 0.999, while the SAP depth stayed constant at 3.9 %.
- **TIC 79531204:** a convincing transit from a background EB 19″ away.
- **S108:** dips at BTJD 4310.65, 4311.2 and 4316–17 appeared on many stars at once: systematics.
- **HD 11506:** a "new" pair of transits had already been reported on ExoFOP by another user, as files only.
- **TOI-4706.01, TOI-1892:** the true periods were recoverable, but the TFOP working group already tracked them, or the catalog had linked a shallow dip to a real transit. Check ExoFOP follow-up before claiming a correction.

## 7. Operational lessons
- Jobs detached with `&` or `nohup` lost per-call proxy credentials and failed en masse. Use supervised background jobs.
- **Service outages:** CDS was down for hours; ESA TAP returned 429 for anonymous users. Mirrors are listed in `catalogs-and-novelty.md`.
- A 5-h, 400k-star QLP run was offloaded to an idle desktop at the lowest priority. Results were copied back with verified line counts, and the machine was then powered off as the owner asked.
- A human approved every external action (account emails, uploads). Holding the uploads until the full survey was analysed produced one coherent package instead of piecemeal posts, and it showed that a CTOI was not the right channel before anything was sent.
