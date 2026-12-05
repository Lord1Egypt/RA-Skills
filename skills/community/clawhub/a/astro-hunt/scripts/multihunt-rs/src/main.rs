mod bls;
mod catalog;
mod detrend;
mod npz;

use std::collections::BTreeMap;
use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Instant;

use anyhow::{Context, Result, bail};
use rayon::prelude::*;
use serde::Serialize;

use crate::bls::{BlsCandidate, SearchBand, search_and_vet};
use crate::catalog::{KnownCatalogs, StarMeta, SystematicsMap, load_metadata_and_sys};
use crate::detrend::{fast_detrend, load_and_stitch, mad_sigma, sanitize_for_bls};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Mode {
    /// Long-period & warm multi-sector transits (P = 7.5 - 45 d) on >=2 sector stars.
    Long,
    /// Mid-period multi-sector small planets & active dwarfs (P = 1.2 - 8.5 d).
    Mid,
    /// Short-period multi-sector planets (P = 0.50 - 1.30 d) with fast quadratic detrender.
    Short,
    /// Ultra-short-period (P = 0.20 - 0.56 d) with 0.28 d fast detrender.
    Usp,
}

#[derive(Serialize)]
struct HitRecord {
    tic: u64,
    sectors: Vec<u8>,
    known: String,
    tmag: Option<f64>,
    teff: Option<f64>,
    rad: Option<f64>,
    ra: Option<f64>,
    dec: Option<f64>,
    crowd: Option<f64>,
    rp_rearth_est: Option<f64>,
    sys_bad_frac: f64,
    #[serde(flatten)]
    cand: BlsCandidate,
}

struct TargetStar {
    tic: u64,
    files: Vec<(u8, PathBuf)>,
    meta: StarMeta,
    known: String,
}

fn collect_star_files(results_dir: &Path) -> Result<BTreeMap<u64, Vec<(u8, PathBuf)>>> {
    let mut map: BTreeMap<u64, Vec<(u8, PathBuf)>> = BTreeMap::new();
    for (s_num, s_name) in crate::catalog::discover_sectors(results_dir)? {
        let dir = results_dir.join(&s_name).join("binned");
        if !dir.exists() {
            continue;
        }
        for entry in fs::read_dir(&dir)? {
            let entry = entry?;
            let path = entry.path();
            if path.extension().and_then(|e| e.to_str()) != Some("npz") {
                continue;
            }
            if let Some(stem) = path.file_stem().and_then(|s| s.to_str())
                && let Ok(tic) = stem.parse::<u64>()
            {
                map.entry(tic).or_default().push((s_num, path));
            }
        }
    }
    for v in map.values_mut() {
        v.sort_by_key(|(s, _)| *s);
    }
    Ok(map)
}

fn eval_sys_frac(
    cand: &BlsCandidate,
    t: &[f64],
    sector_idx: &[u8],
    meta: &StarMeta,
    sys: &SystematicsMap,
) -> f64 {
    if cand.transit_times.is_empty() {
        return 0.0;
    }
    let mut bad = 0usize;
    for &tc in &cand.transit_times {
        let idx = t
            .partition_point(|&x| x < tc)
            .min(t.len().saturating_sub(1));
        let s = sector_idx[idx];
        if let Some(&cam) = meta.cams.get(&s)
            && sys.is_systematic_epoch(s, cam, tc)
        {
            bad += 1;
        }
    }
    (bad as f64) / (cand.transit_times.len() as f64)
}

fn process_star(
    tic: u64,
    files: &[(u8, PathBuf)],
    meta: &StarMeta,
    known: &str,
    sys: &SystematicsMap,
    mode: Mode,
) -> Option<HitRecord> {
    let borrowed: Vec<(u8, &Path)> = files.iter().map(|(s, p)| (*s, p.as_path())).collect();
    let curve = load_and_stitch(&borrowed).ok()?;
    let mut r_std = sanitize_for_bls(
        &curve.t,
        &curve.r_std,
        &curve.bkg_z,
        &curve.seg_id,
        5.0,
        0.35,
        4.5,
    );
    // Also mask camera-wide systematic glitch epochs before BLS ever sees them!
    for i in 0..curve.t.len() {
        if r_std[i].is_finite()
            && let Some(&cam) = meta.cams.get(&curve.sector_idx[i])
            && sys.is_systematic_epoch(curve.sector_idx[i], cam, curve.t[i])
        {
            r_std[i] = f64::NAN;
        }
    }

    let (band, min_snr, min_sde) = match mode {
        Mode::Long => (
            SearchBand {
                p_min: 7.5,
                p_max: 45.0,
                oversample: 1.8,
                min_dur_days: 0.05,
                max_dur_days: 0.42,
            },
            7.5,
            5.0,
        ),
        Mode::Mid => (
            SearchBand {
                p_min: 1.20,
                p_max: 8.5,
                oversample: 1.5,
                min_dur_days: 0.03,
                max_dur_days: 0.26,
            },
            8.5,
            5.5,
        ),
        Mode::Short => (
            SearchBand {
                p_min: 0.50,
                p_max: 1.30,
                oversample: 1.5,
                min_dur_days: 0.02,
                max_dur_days: 0.12,
            },
            9.0,
            5.5,
        ),
        Mode::Usp => (
            SearchBand {
                p_min: 0.20,
                p_max: 0.56,
                oversample: 1.5,
                min_dur_days: 0.014,
                max_dur_days: 0.055,
            },
            9.0,
            5.5,
        ),
    };

    let mask_sys = |arr: &mut [f64]| {
        for i in 0..curve.t.len() {
            if arr[i].is_finite()
                && let Some(&cam) = meta.cams.get(&curve.sector_idx[i])
                && sys.is_systematic_epoch(curve.sector_idx[i], cam, curve.t[i])
            {
                arr[i] = f64::NAN;
            }
        }
    };

    let cand = match mode {
        Mode::Long => {
            let c1 = search_and_vet(
                &curve.t,
                &r_std,
                &curve.bkg_z,
                &curve.c1_z,
                &curve.c2_z,
                &curve.seg_id,
                &curve.sector_idx,
                band,
                "std1.5d",
                min_snr,
                min_sde,
            );
            let sig_std = mad_sigma(&r_std);
            if sig_std.is_finite() && sig_std > 0.002 {
                let mut r_med = sanitize_for_bls(
                    &curve.t,
                    &fast_detrend(&curve.t, &curve.f_raw, &curve.seg_id, 0.75),
                    &curve.bkg_z,
                    &curve.seg_id,
                    5.0,
                    0.35,
                    4.5,
                );
                mask_sys(&mut r_med);
                let sig_med = mad_sigma(&r_med);
                if sig_med.is_finite() && sig_med < 0.80 * sig_std {
                    let c2 = search_and_vet(
                        &curve.t,
                        &r_med,
                        &curve.bkg_z,
                        &curve.c1_z,
                        &curve.c2_z,
                        &curve.seg_id,
                        &curve.sector_idx,
                        band,
                        "fast0.75d",
                        min_snr,
                        min_sde,
                    );
                    match (c1, c2) {
                        (Some(a), Some(b)) => Some(if b.snr_phase > a.snr_phase { b } else { a }),
                        (a, b) => a.or(b),
                    }
                } else {
                    c1
                }
            } else {
                c1
            }
        }
        Mode::Mid | Mode::Short => {
            let sig_std = mad_sigma(&r_std);
            let use_fast = sig_std.is_finite() && sig_std > 0.0012;
            let win = if mode == Mode::Short { 0.38 } else { 0.50 };
            if use_fast {
                let mut r_fast = sanitize_for_bls(
                    &curve.t,
                    &fast_detrend(&curve.t, &curve.f_raw, &curve.seg_id, win),
                    &curve.bkg_z,
                    &curve.seg_id,
                    5.0,
                    0.35,
                    4.5,
                );
                mask_sys(&mut r_fast);
                let sig_fast = mad_sigma(&r_fast);
                if sig_fast.is_finite() && sig_fast < 0.85 * sig_std {
                    search_and_vet(
                        &curve.t,
                        &r_fast,
                        &curve.bkg_z,
                        &curve.c1_z,
                        &curve.c2_z,
                        &curve.seg_id,
                        &curve.sector_idx,
                        band,
                        "quad_fast",
                        min_snr,
                        min_sde,
                    )
                } else {
                    search_and_vet(
                        &curve.t,
                        &r_std,
                        &curve.bkg_z,
                        &curve.c1_z,
                        &curve.c2_z,
                        &curve.seg_id,
                        &curve.sector_idx,
                        band,
                        "std1.5d",
                        min_snr,
                        min_sde,
                    )
                }
            } else {
                search_and_vet(
                    &curve.t,
                    &r_std,
                    &curve.bkg_z,
                    &curve.c1_z,
                    &curve.c2_z,
                    &curve.seg_id,
                    &curve.sector_idx,
                    band,
                    "std1.5d",
                    min_snr,
                    min_sde,
                )
            }
        }
        Mode::Usp => {
            let mut r_usp = sanitize_for_bls(
                &curve.t,
                &fast_detrend(&curve.t, &curve.f_raw, &curve.seg_id, 0.28),
                &curve.bkg_z,
                &curve.seg_id,
                5.0,
                0.35,
                4.5,
            );
            mask_sys(&mut r_usp);
            search_and_vet(
                &curve.t,
                &r_usp,
                &curve.bkg_z,
                &curve.c1_z,
                &curve.c2_z,
                &curve.seg_id,
                &curve.sector_idx,
                band,
                "usp0.28d",
                min_snr,
                min_sde,
            )
        }
    }?;

    let sys_bad_frac = eval_sys_frac(&cand, &curve.t, &curve.sector_idx, meta, sys);
    let rp_rearth_est = meta.rad.map(|r_sun| r_sun * 109.076 * cand.depth.sqrt());
    let sectors = files.iter().map(|(s, _)| *s).collect();

    Some(HitRecord {
        tic,
        sectors,
        known: known.to_string(),
        tmag: meta.tmag,
        teff: meta.teff,
        rad: meta.rad,
        ra: meta.ra,
        dec: meta.dec,
        crowd: meta.crowd,
        rp_rearth_est,
        sys_bad_frac,
        cand,
    })
}

fn is_clean_planet_candidate(h: &HitRecord, mode: Mode) -> bool {
    let c = &h.cand;
    if !h.known.is_empty() {
        return false;
    }
    if h.rad.is_some_and(|r| r > 3.5) {
        return false;
    }
    if h.crowd.is_some_and(|cr| cr < 0.4) {
        return false;
    }
    if h.sys_bad_frac > 0.35 {
        return false;
    }
    if c.depth <= 0.0 || c.depth > 0.05 {
        return false;
    }
    if c.snr_phase < 6.0 || c.sde_robust < 5.2 {
        return false;
    }
    if c.max_single_frac > 0.72 {
        return false;
    }
    if c.sec_ratio > 0.35 || c.max_off_phase_ratio > 0.55 {
        return false;
    }
    if c.odd_even_ratio > 0.45 {
        return false;
    }
    if c.oot_flat > 0.22 || c.sin_amp_ratio > 0.60 {
        return false;
    }
    // Reject obvious scattered-light background spikes; do NOT hard-reject centroid shift
    // on crowded visual binaries (like TIC 65344135!) — vet those with TPF difference imaging.
    if c.bkg_sig.abs() > 5.0 {
        return false;
    }
    if h.crowd.is_some_and(|cr| cr > 0.90) && (c.c1_sig.abs() > 5.5 || c.c2_sig.abs() > 5.5) {
        return false;
    }
    match mode {
        Mode::Long => c.n_transits_good >= 2 && c.n_transits_null == 0,
        Mode::Mid => c.n_transits_good >= 4 && c.n_transits_null <= c.n_epochs_covered / 4,
        Mode::Short => c.n_transits_good >= 10 && c.n_transits_null <= c.n_epochs_covered / 4,
        Mode::Usp => c.n_transits_good >= 15 && c.n_transits_null <= c.n_epochs_covered / 3,
    }
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let mut mode = Mode::Long;
    let mut workers = 6usize;
    let mut unknown_only = false;
    let mut include_single_sector = false;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--mode" => {
                i += 1;
                mode = match args.get(i).map(String::as_str) {
                    Some("long") => Mode::Long,
                    Some("mid") => Mode::Mid,
                    Some("short") => Mode::Short,
                    Some("usp") => Mode::Usp,
                    other => bail!("unknown --mode {other:?} (use long|mid|short|usp)"),
                };
            }
            "--workers" => {
                i += 1;
                workers = args.get(i).context("missing --workers value")?.parse()?;
            }
            "--unknown-only" => unknown_only = true,
            "--include-single" => include_single_sector = true,
            other => bail!("unknown arg {other}"),
        }
        i += 1;
    }

    rayon::ThreadPoolBuilder::new()
        .num_threads(workers)
        .build_global()
        .ok();

    // Workspace layout shared with the Python scripts: $ASTRO_HUNT_HOME/{data,results}.
    let root =
        std::env::var_os("ASTRO_HUNT_HOME").map_or_else(|| PathBuf::from("."), PathBuf::from);
    let res_dir = root.join("results");
    let out_dir = res_dir.join("multihunt");
    fs::create_dir_all(&out_dir)?;

    let t0 = Instant::now();
    let catalogs = KnownCatalogs::load(&root.join("data"))?;
    let (meta_map, sys_map) = load_metadata_and_sys(&res_dir)?;
    let star_files = collect_star_files(&res_dir)?;

    let min_sectors = if include_single_sector { 1 } else { 2 };
    let targets: Vec<TargetStar> = star_files
        .into_iter()
        .filter_map(|(tic, files)| {
            if files.len() < min_sectors {
                return None;
            }
            let meta = meta_map.get(&tic).cloned().unwrap_or_default();
            if meta.rad.is_some_and(|r| r > 5.0) {
                return None;
            }
            if meta.crowd.is_some_and(|c| c < 0.35) {
                return None;
            }
            let known = catalogs.flags(tic);
            if unknown_only && !known.is_empty() {
                return None;
            }
            Some(TargetStar {
                tic,
                files,
                meta,
                known,
            })
        })
        .collect();

    let mode_name = match mode {
        Mode::Long => "long",
        Mode::Mid => "mid",
        Mode::Short => "short",
        Mode::Usp => "usp",
    };
    eprintln!(
        "[{mode_name}] Loaded catalogs (TOI={}, CTOI={}, TCE={}, EB={}); scanning {} stars on {} workers...",
        catalogs.toi.len(),
        catalogs.ctoi.len(),
        catalogs.tce.len(),
        catalogs.eb.len(),
        targets.len(),
        workers
    );

    let done = AtomicUsize::new(0);
    let total = targets.len();
    let hits: Vec<HitRecord> = targets
        .par_iter()
        .filter_map(|star| {
            let hit = process_star(
                star.tic,
                &star.files,
                &star.meta,
                &star.known,
                &sys_map,
                mode,
            );
            let n = done.fetch_add(1, Ordering::Relaxed) + 1;
            if n.is_multiple_of(500) || n == total {
                eprintln!(
                    "  progress {n}/{total} ({:.1}s)",
                    t0.elapsed().as_secs_f64()
                );
            }
            hit
        })
        .collect();

    // Write all raw hits.
    let all_path = out_dir.join(format!("hits_{mode_name}.jsonl"));
    {
        let mut w = BufWriter::new(File::create(&all_path)?);
        for h in &hits {
            serde_json::to_writer(&mut w, h)?;
            w.write_all(b"\n")?;
        }
    }

    // Filter clean unknown planet candidates & rank by snr_phase.
    let mut clean: Vec<&HitRecord> = hits
        .iter()
        .filter(|h| is_clean_planet_candidate(h, mode))
        .collect();
    clean.sort_by(|a, b| b.cand.snr_phase.total_cmp(&a.cand.snr_phase));

    let clean_path = out_dir.join(format!("clean_{mode_name}.json"));
    serde_json::to_writer_pretty(File::create(&clean_path)?, &clean)?;

    // Also save unknown non-EB deep/weird signals (could be new EBs or eccentric EBs!).
    let mut unknown_all: Vec<&HitRecord> = hits.iter().filter(|h| h.known.is_empty()).collect();
    unknown_all.sort_by(|a, b| b.cand.snr_phase.total_cmp(&a.cand.snr_phase));
    let unk_path = out_dir.join(format!("unknown_{mode_name}.json"));
    serde_json::to_writer_pretty(File::create(&unk_path)?, &unknown_all)?;

    let known_recovered = hits
        .iter()
        .filter(|h| h.known.contains('T') || h.known.contains('C'))
        .count();
    println!(
        "DONE [{mode_name}] in {:.1}s | scanned={total} | raw_hits={} (known TOI/CTOI recovered={known_recovered}) | unknown_all={} | clean_planet_candidates={}",
        t0.elapsed().as_secs_f64(),
        hits.len(),
        unknown_all.len(),
        clean.len()
    );
    println!("Top clean unknown candidates:");
    for h in clean.iter().take(25) {
        let c = &h.cand;
        println!(
            "  TIC {:>10} sec={:?} P={:7.4}d dur={:4.1}h dep={:6.0}ppm Rp={:5.1}Re snr_w={:5.1} snr_p={:5.1} sde={:5.1} ntr={}/{} max1={:.2} oe={:.2} sec={:.2} flat={:.2} u={:.2} bkg/c1/c2={:.1}/{:.1}/{:.1} Tmag={:.1} R*={:.2}",
            h.tic,
            h.sectors,
            c.period,
            c.dur_hours,
            c.depth * 1e6,
            h.rp_rearth_est.unwrap_or(-1.0),
            c.snr_white,
            c.snr_phase,
            c.sde,
            c.n_transits_good,
            c.n_epochs_covered,
            c.max_single_frac,
            c.odd_even_ratio,
            c.sec_ratio,
            c.oot_flat,
            c.u_shape,
            c.bkg_sig,
            c.c1_sig,
            c.c2_sig,
            h.tmag.unwrap_or(-1.0),
            h.rad.unwrap_or(-1.0),
        );
    }

    Ok(())
}
