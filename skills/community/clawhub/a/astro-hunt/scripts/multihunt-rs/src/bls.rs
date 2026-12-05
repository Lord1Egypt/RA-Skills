use serde::Serialize;

use crate::detrend::{mad_sigma, median_of_slice};

#[derive(Debug, Clone, Copy)]
pub struct SearchBand {
    pub p_min: f64,
    pub p_max: f64,
    pub oversample: f64,
    pub min_dur_days: f64,
    pub max_dur_days: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct BlsCandidate {
    pub period: f64,
    pub t0: f64,
    pub dur_days: f64,
    pub dur_hours: f64,
    pub depth: f64,
    pub snr_white: f64,
    pub snr_phase: f64,
    pub sde: f64,
    pub sde_robust: f64,
    pub n_epochs_covered: usize,
    pub n_transits_good: usize,
    pub n_transits_null: usize,
    pub max_single_frac: f64,
    pub odd_depth: f64,
    pub even_depth: f64,
    pub odd_even_ratio: f64,
    pub sec_depth: f64,
    pub sec_ratio: f64,
    pub max_off_phase_ratio: f64,
    pub oot_flat: f64,
    pub sin_amp_ratio: f64,
    pub u_shape: f64,
    pub bkg_sig: f64,
    pub c1_sig: f64,
    pub c2_sig: f64,
    pub min_edge_d: f64,
    pub sig_flux: f64,
    pub n_points: usize,
    pub span_days: f64,
    pub detrend_mode: &'static str,
    pub transit_times: Vec<f64>,
    pub transit_depths: Vec<f64>,
}

/// Keplerian central-transit duration (days) for a solar-density star at period `p` (days).
#[inline]
fn solar_transit_dur(p: f64) -> f64 {
    0.0545 * p.cbrt()
}

/// Builds an Ofir (2014) optimal frequency grid so adjacent periods never smear a transit
/// by more than `1 / oversample` of a characteristic transit duration across `span`.
pub fn build_period_grid(band: SearchBand, span: f64) -> Vec<f64> {
    let f_min = 1.0 / band.p_max;
    let f_max = 1.0 / band.p_min;
    let span_eff = span.max(10.0);
    let mut periods = Vec::with_capacity(12_000);
    let mut f = f_min;
    while f <= f_max {
        let p = 1.0 / f;
        periods.push(p);
        let dur_ref = (0.75 * solar_transit_dur(p)).clamp(band.min_dur_days, band.max_dur_days);
        let df = (dur_ref / (band.oversample * span_eff * span_eff)).max(2.0e-6);
        f += df;
    }
    periods
}

struct PeriodEval {
    sr: f64,
    depth: f64,
    t0: f64,
    dur: f64,
}

struct BlsScratch {
    bin_sum: Vec<f64>,
    bin_cnt: Vec<u32>,
    pref_sum: Vec<f64>,
    pref_cnt: Vec<u32>,
}

impl BlsScratch {
    fn new(max_bins: usize) -> Self {
        Self {
            bin_sum: vec![0.0; max_bins],
            bin_cnt: vec![0; max_bins],
            pref_sum: vec![0.0; 2 * max_bins + 1],
            pref_cnt: vec![0; 2 * max_bins + 1],
        }
    }
}

/// Evaluates phase-binned Box-Least-Squares for a single period `p` using circular prefix sums.
/// Assumes `y` is zero-mean (`sum(y) == 0`), so maximizing `SR^2 = s_in^2 / (n_in * (N - n_in))`
/// for `s_in < 0` is algebraically exact with zero `sqrt()` calls in the inner loop!
#[allow(clippy::too_many_arguments)]
fn eval_period(
    t: &[f64],
    y: &[f64],
    t_ref: f64,
    n_tot: u32,
    p: f64,
    min_dur: f64,
    max_dur: f64,
    nb: usize,
    sc: &mut BlsScratch,
) -> PeriodEval {
    let bsum = &mut sc.bin_sum[..nb];
    let bcnt = &mut sc.bin_cnt[..nb];
    bsum.fill(0.0);
    bcnt.fill(0);

    let inv_p = 1.0 / p;
    let nb_f = nb as f64;
    for (&ti, &yi) in t.iter().zip(y.iter()) {
        let u = (ti - t_ref) * inv_p;
        let ph = u - u.floor();
        let bi = (ph * nb_f) as usize;
        // Safety against floating rounding to `nb`.
        let bi = if bi < nb { bi } else { nb - 1 };
        bsum[bi] += yi;
        bcnt[bi] += 1;
    }

    let psum = &mut sc.pref_sum[..=2 * nb];
    let pcnt = &mut sc.pref_cnt[..=2 * nb];
    psum[0] = 0.0;
    pcnt[0] = 0;
    for i in 0..nb {
        psum[i + 1] = psum[i] + bsum[i];
        pcnt[i + 1] = pcnt[i] + bcnt[i];
    }
    for i in 0..nb {
        psum[nb + i + 1] = psum[nb + i] + bsum[i];
        pcnt[nb + i + 1] = pcnt[nb + i] + bcnt[i];
    }

    // Physical transit duration ladder around Keplerian solar duration.
    let dur0 = solar_transit_dur(p);
    let dur_cap = max_dur.min(0.16 * p);
    let factors = [0.50_f64, 0.85, 1.35, 2.10];
    let mut widths = [0usize; 4];
    let mut n_widths = 0usize;
    for &fac in &factors {
        let d = (fac * dur0).clamp(min_dur, dur_cap);
        let w = ((d * inv_p * nb_f).round() as usize).clamp(1, nb / 5);
        if n_widths == 0 || widths[n_widths - 1] != w {
            widths[n_widths] = w;
            n_widths += 1;
        }
    }

    let n_tot_f = f64::from(n_tot);
    let mut best_sr2 = 0.0_f64;
    let mut best_s_in = 0.0_f64;
    let mut best_n_in = 1u32;
    let mut best_start = 0usize;
    let mut best_w = 1usize;

    for &w in &widths[..n_widths] {
        for start in 0..nb {
            let n_in = pcnt[start + w] - pcnt[start];
            if n_in < 3 || n_tot - n_in < 20 {
                continue;
            }
            let s_in = psum[start + w] - psum[start];
            if s_in >= 0.0 {
                continue;
            }
            let n_in_f = f64::from(n_in);
            let sr2 = (s_in * s_in) / (n_in_f * (n_tot_f - n_in_f));
            if sr2 > best_sr2 {
                best_sr2 = sr2;
                best_s_in = s_in;
                best_n_in = n_in;
                best_start = start;
                best_w = w;
            }
        }
    }

    let best_sr = (best_sr2 * n_tot_f).sqrt();
    let best_depth = if best_sr2 > 0.0 {
        let n_in_f = f64::from(best_n_in);
        -best_s_in * n_tot_f / (n_in_f * (n_tot_f - n_in_f))
    } else {
        0.0
    };
    let mid_phase = ((best_start as f64) + 0.5 * (best_w as f64)) / nb_f;
    let t0 = t_ref + (mid_phase % 1.0) * p;
    let dur = (best_w as f64) * p / nb_f;
    PeriodEval {
        sr: best_sr,
        depth: best_depth,
        t0,
        dur,
    }
}

#[inline]
fn wrapped_phase_days(t: f64, p: f64, t0: f64) -> f64 {
    let mut x = (t - t0 + 0.5 * p) % p;
    if x < 0.0 {
        x += p;
    }
    x - 0.5 * p
}

/// Solves a small linear system `A x = b` via Gaussian elimination with partial pivoting.
fn solve_linear_5(mut a: [[f64; 5]; 5], mut b: [f64; 5]) -> Option<[f64; 5]> {
    for col in 0..5 {
        let mut piv = col;
        let mut max_v = a[col][col].abs();
        for (row, r_vals) in a.iter().enumerate().skip(col + 1) {
            if r_vals[col].abs() > max_v {
                max_v = r_vals[col].abs();
                piv = row;
            }
        }
        if max_v < 1e-14 {
            return None;
        }
        a.swap(col, piv);
        b.swap(col, piv);
        let diag = a[col][col];
        for row in (col + 1)..5 {
            let f = a[row][col] / diag;
            b[row] -= f * b[col];
            for k in col..5 {
                a[row][k] -= f * a[col][k];
            }
        }
    }
    let mut x = [0.0; 5];
    for row in (0..5).rev() {
        let mut s = b[row];
        for k in (row + 1)..5 {
            s -= a[row][k] * x[k];
        }
        x[row] = s / a[row][row];
    }
    Some(x)
}

/// Fits `c0 + c1*sin(wt) + c2*cos(wt) + c3*sin(2wt) + c4*cos(2wt)` and returns combined harmonic amplitude.
fn harmonic_amplitude(t: &[f64], y: &[f64], p: f64) -> f64 {
    let w = 2.0 * std::f64::consts::PI / p;
    let mut ata = [[0.0_f64; 5]; 5];
    let mut aty = [0.0_f64; 5];
    for (&ti, &yi) in t.iter().zip(y.iter()) {
        let (s1, c1) = (w * ti).sin_cos();
        let (s2, c2) = (2.0 * w * ti).sin_cos();
        let row = [1.0, s1, c1, s2, c2];
        for r in 0..5 {
            aty[r] += row[r] * yi;
            for c in r..5 {
                ata[r][c] += row[r] * row[c];
            }
        }
    }
    for r in 0..5 {
        for c in 0..r {
            ata[r][c] = ata[c][r];
        }
    }
    if let Some(c) = solve_linear_5(ata, aty) {
        c[1].hypot(c[2]) + c[3].hypot(c[4])
    } else {
        0.0
    }
}

/// Computes stacked in-transit vs local out-of-transit shift significance for an auxiliary series.
fn aux_shift_sigma(t: &[f64], aux: &[f64], p: f64, t0: f64, dur: f64) -> f64 {
    let half = 0.5 * dur;
    let mut in_vals = Vec::new();
    let mut out_vals = Vec::new();
    for (&ti, &ai) in t.iter().zip(aux.iter()) {
        if !ai.is_finite() {
            continue;
        }
        let ap = wrapped_phase_days(ti, p, t0).abs();
        if ap <= half {
            in_vals.push(ai);
        } else if ap > 1.5 * dur && ap < (3.5 * dur).max(0.5) {
            out_vals.push(ai);
        }
    }
    if in_vals.len() < 4 || out_vals.len() < 15 {
        return 0.0;
    }
    let in_mean = in_vals.iter().sum::<f64>() / (in_vals.len() as f64);
    let out_med = median_of_slice(&out_vals);
    let out_sig = mad_sigma(&out_vals);
    if !out_sig.is_finite() || out_sig <= 1e-12 {
        return 0.0;
    }
    (in_mean - out_med) / (out_sig / (in_vals.len() as f64).sqrt())
}

/// Full 2-stage BLS search + astrophysical vetting on a single light curve.
/// When `band.p_max < 10.0` and `span > 35.0`, automatically uses semi-coherent Stage-1
/// (incoherent quadrature sum across sectors on a 27.5 d grid -> 9x faster!) followed by
/// full-baseline coherent Stage-2 refinement around the top 4 candidate period peaks.
#[allow(clippy::too_many_arguments)]
pub fn search_and_vet(
    t_all: &[f64],
    y_all: &[f64],
    bkg_all: &[f64],
    c1_all: &[f64],
    c2_all: &[f64],
    seg_all: &[u32],
    sector_all: &[u8],
    band: SearchBand,
    detrend_mode: &'static str,
    min_snr: f64,
    min_sde: f64,
) -> Option<BlsCandidate> {
    // Extract finite points.
    let mut t = Vec::with_capacity(t_all.len());
    let mut y = Vec::with_capacity(y_all.len());
    let mut bkg = Vec::with_capacity(bkg_all.len());
    let mut c1 = Vec::with_capacity(c1_all.len());
    let mut c2 = Vec::with_capacity(c2_all.len());
    let mut seg = Vec::with_capacity(seg_all.len());
    let mut sec = Vec::with_capacity(sector_all.len());

    for i in 0..t_all.len() {
        if t_all[i].is_finite() && y_all[i].is_finite() {
            t.push(t_all[i]);
            y.push(y_all[i]);
            bkg.push(bkg_all[i]);
            c1.push(c1_all[i]);
            c2.push(c2_all[i]);
            seg.push(seg_all[i]);
            sec.push(sector_all[i]);
        }
    }
    let n = t.len();
    if n < 300 {
        return None;
    }
    let span = t[n - 1] - t[0];
    if span < 1.5 * band.p_min {
        return None;
    }
    let sig = mad_sigma(&y);
    if !sig.is_finite() || sig <= 1e-9 {
        return None;
    }

    let t_ref = t[0];
    let y_mean = y.iter().sum::<f64>() / (n as f64);
    let y_zm: Vec<f64> = y.iter().map(|&v| v - y_mean).collect();
    let n_tot = n as u32;

    let use_semicoherent = band.p_max < 10.0 && span > 35.0;

    let (best_p, best_fine, sde, sde_robust) = if use_semicoherent {
        // Group points by sector for fast 27.5-day semi-coherent Stage 1.
        let mut unique_secs: Vec<u8> = sec.clone();
        unique_secs.sort_unstable();
        unique_secs.dedup();
        let mut sec_chunks: Vec<(Vec<f64>, Vec<f64>, f64)> = Vec::new();
        for &sid in &unique_secs {
            let mut ts = Vec::new();
            let mut ys = Vec::new();
            for i in 0..n {
                if sec[i] == sid {
                    ts.push(t[i]);
                    ys.push(y[i]);
                }
            }
            if ts.len() >= 150 {
                let m = ys.iter().sum::<f64>() / (ys.len() as f64);
                for v in &mut ys {
                    *v -= m;
                }
                let t0s = ts[0];
                sec_chunks.push((ts, ys, t0s));
            }
        }
        if sec_chunks.is_empty() {
            return None;
        }
        let periods = build_period_grid(band, 27.5);
        if periods.len() < 20 {
            return None;
        }
        let s1_nb: usize = if band.p_max <= 1.0 { 64 } else { 144 };
        let mut scratch = BlsScratch::new(s1_nb);
        let mut srs = Vec::with_capacity(periods.len());
        for &p in &periods {
            let mut sr2_sum = 0.0_f64;
            for (ts, ys, t0s) in &sec_chunks {
                let ev = eval_period(
                    ts,
                    ys,
                    *t0s,
                    ts.len() as u32,
                    p,
                    band.min_dur_days,
                    band.max_dur_days,
                    s1_nb,
                    &mut scratch,
                );
                sr2_sum += ev.sr * ev.sr;
            }
            srs.push(sr2_sum.sqrt());
        }
        let max_sr = srs.iter().copied().fold(0.0_f64, f64::max);
        if max_sr / sig < min_snr * 0.78 {
            return None;
        }
        let mean_sr = srs.iter().sum::<f64>() / (srs.len() as f64);
        let var_sr = srs
            .iter()
            .map(|&v| {
                let d = v - mean_sr;
                d * d
            })
            .sum::<f64>()
            / (srs.len() as f64);
        let sde = (max_sr - mean_sr) / (var_sr.sqrt() + 1e-12);
        let med_sr = median_of_slice(&srs);
        let mad_sr = mad_sigma(&srs);
        let sde_robust = if mad_sr.is_finite() && mad_sr > 1e-12 {
            (max_sr - med_sr) / mad_sr
        } else {
            sde
        };
        if sde_robust < min_sde * 0.85 {
            return None;
        }

        // Pick top 4 well-separated peaks from semi-coherent Stage 1 and refine coherently over full span.
        let mut order: Vec<usize> = (0..srs.len()).collect();
        order.sort_by(|&a, &b| srs[b].total_cmp(&srs[a]));
        let mut peak_ps: Vec<f64> = Vec::with_capacity(4);
        for idx in order {
            let pc = periods[idx];
            if peak_ps.iter().all(|&pp| (pc - pp).abs() / pp > 0.015) {
                peak_ps.push(pc);
                if peak_ps.len() == 4 {
                    break;
                }
            }
        }

        let fine_nb: usize = if band.p_max <= 1.0 { 128 } else { 320 };
        let mut fine_scratch = BlsScratch::new(fine_nb);
        let mut best_p = peak_ps[0];
        let mut best_fine = PeriodEval {
            sr: -1.0,
            depth: 0.0,
            t0: t_ref,
            dur: band.min_dur_days,
        };
        for pc in peak_ps {
            // Span of +/- 0.8% around Stage-1 peak, sampled finely for full coherent span.
            let p_lo = (pc * 0.992).max(band.p_min);
            let p_hi = (pc * 1.008).min(band.p_max);
            let dur_ref =
                (0.75 * solar_transit_dur(pc)).clamp(band.min_dur_days, band.max_dur_days);
            let df_fine = (dur_ref / (2.5 * span * span)).max(1.5e-6);
            let f_lo = 1.0 / p_hi;
            let f_hi = 1.0 / p_lo;
            let steps = (((f_hi - f_lo) / df_fine).ceil() as usize).clamp(120, 700);
            for k in 0..=steps {
                let f = f_lo + (f_hi - f_lo) * (k as f64) / (steps as f64);
                let p = 1.0 / f;
                let ev = eval_period(
                    &t,
                    &y_zm,
                    t_ref,
                    n_tot,
                    p,
                    band.min_dur_days,
                    band.max_dur_days,
                    fine_nb,
                    &mut fine_scratch,
                );
                if ev.sr > best_fine.sr {
                    best_fine = ev;
                    best_p = p;
                }
            }
        }
        (best_p, best_fine, sde, sde_robust)
    } else {
        // Coherent full-span Stage 1 (with 20-min pair-binning for long periods).
        let (t_s1, y_s1): (Vec<f64>, Vec<f64>) = if band.min_dur_days >= 0.04 && n > 1000 {
            let mut ts = Vec::with_capacity(n / 2 + 1);
            let mut ys = Vec::with_capacity(n / 2 + 1);
            let mut i = 0;
            while i < n {
                if i + 1 < n && seg[i] == seg[i + 1] && (t[i + 1] - t[i]) < 0.02 {
                    ts.push(0.5 * (t[i] + t[i + 1]));
                    ys.push(0.5 * (y_zm[i] + y_zm[i + 1]));
                    i += 2;
                } else {
                    ts.push(t[i]);
                    ys.push(y_zm[i]);
                    i += 1;
                }
            }
            let m = ys.iter().sum::<f64>() / (ys.len() as f64);
            for v in &mut ys {
                *v -= m;
            }
            (ts, ys)
        } else {
            (t.clone(), y_zm.clone())
        };
        let n_s1 = t_s1.len() as u32;
        let sig_s1 = mad_sigma(&y_s1);
        let sig_s1 = if sig_s1.is_finite() && sig_s1 > 1e-9 {
            sig_s1
        } else {
            sig
        };

        let periods = build_period_grid(band, span);
        if periods.len() < 20 {
            return None;
        }
        let max_bins = if band.p_max > 15.0 { 640 } else { 256 };
        let mut scratch = BlsScratch::new(max_bins);
        let mut srs = Vec::with_capacity(periods.len());
        let mut best_idx = 0usize;
        let mut best_eval = PeriodEval {
            sr: -1.0,
            depth: 0.0,
            t0: t_ref,
            dur: band.min_dur_days,
        };

        for (idx, &p) in periods.iter().enumerate() {
            let nb = if p > 22.0 {
                640
            } else if p > 10.0 {
                384
            } else {
                224
            }
            .min(max_bins);
            let ev = eval_period(
                &t_s1,
                &y_s1,
                t_ref,
                n_s1,
                p,
                band.min_dur_days,
                band.max_dur_days,
                nb,
                &mut scratch,
            );
            srs.push(ev.sr);
            if ev.sr > best_eval.sr {
                best_eval = ev;
                best_idx = idx;
            }
        }

        let snr_coarse = best_eval.sr / sig_s1;
        if snr_coarse < min_snr * 0.80 {
            return None;
        }

        let mean_sr = srs.iter().sum::<f64>() / (srs.len() as f64);
        let var_sr = srs
            .iter()
            .map(|&v| {
                let d = v - mean_sr;
                d * d
            })
            .sum::<f64>()
            / (srs.len() as f64);
        let sde = (best_eval.sr - mean_sr) / (var_sr.sqrt() + 1e-12);
        let med_sr = median_of_slice(&srs);
        let mad_sr = mad_sigma(&srs);
        let sde_robust = if mad_sr.is_finite() && mad_sr > 1e-12 {
            (best_eval.sr - med_sr) / mad_sr
        } else {
            sde
        };
        if sde_robust < min_sde * 0.85 {
            return None;
        }

        let p_coarse = periods[best_idx];
        let p_lo = (p_coarse * 0.9965).max(band.p_min);
        let p_hi = (p_coarse * 1.0035).min(band.p_max);
        let fine_steps = 240usize;
        let fine_nb = if p_coarse > 15.0 { 1024 } else { 512 };
        let mut fine_scratch = BlsScratch::new(fine_nb);
        let mut best_p = p_coarse;
        let mut best_fine = PeriodEval {
            sr: -1.0,
            depth: 0.0,
            t0: t_ref,
            dur: band.min_dur_days,
        };

        for k in 0..=fine_steps {
            let p = p_lo + (p_hi - p_lo) * (k as f64) / (fine_steps as f64);
            let ev = eval_period(
                &t,
                &y_zm,
                t_ref,
                n_tot,
                p,
                band.min_dur_days,
                band.max_dur_days,
                fine_nb,
                &mut fine_scratch,
            );
            if ev.sr > best_fine.sr {
                best_fine = ev;
                best_p = p;
            }
        }
        (best_p, best_fine, sde, sde_robust)
    };

    let p = best_p;
    let t0 = best_fine.t0;
    let dur = best_fine.dur;
    let depth = best_fine.depth;
    let snr_white = best_fine.sr / sig;
    if snr_white < min_snr || sde_robust < min_sde || depth <= 0.0 {
        return None;
    }

    // Precompute segment edges for edge-distance diagnostics.
    let mut seg_bounds: Vec<(u32, f64, f64)> = Vec::new();
    let mut s_start = 0;
    while s_start < n {
        let sid = seg[s_start];
        let mut s_end = s_start + 1;
        while s_end < n && seg[s_end] == sid {
            s_end += 1;
        }
        seg_bounds.push((sid, t[s_start], t[s_end - 1]));
        s_start = s_end;
    }

    // Per-transit epoch diagnostics.
    let k_min = ((t[0] - t0) / p).floor() as i64 - 1;
    let k_max = ((t[n - 1] - t0) / p).ceil() as i64 + 1;
    let half = 0.5 * dur;
    let oot_lo = dur;
    let oot_hi = (3.5 * dur).max(0.45);

    let mut n_epochs_covered = 0usize;
    let mut n_transits_good = 0usize;
    let mut n_transits_null = 0usize;
    let mut transit_times = Vec::new();
    let mut transit_depths = Vec::new();
    let mut contrib_weights = Vec::new();
    let mut odd_vals = Vec::new();
    let mut even_vals = Vec::new();
    let mut min_edge_d = f64::INFINITY;

    for k in k_min..=k_max {
        let tc = t0 + (k as f64) * p;
        if tc < t[0] - half || tc > t[n - 1] + half {
            continue;
        }
        let lo_idx = t.partition_point(|&x| x < tc - oot_hi);
        let hi_idx = t.partition_point(|&x| x <= tc + oot_hi);
        let mut in_sum = 0.0;
        let mut in_n = 0usize;
        let mut out_v = Vec::new();
        let mut nearest_seg = None;
        let mut best_dt = f64::INFINITY;

        for j in lo_idx..hi_idx {
            let dt = (t[j] - tc).abs();
            if dt < best_dt {
                best_dt = dt;
                nearest_seg = Some(seg[j]);
            }
            if dt <= half {
                in_sum += y[j];
                in_n += 1;
            } else if dt >= oot_lo && dt <= oot_hi {
                out_v.push(y[j]);
            }
        }
        // Require transit window to actually have real data coverage (kills gap-straddling ghosts).
        let expected_bins = (dur * 144.0).round() as usize;
        let min_in_bins = ((expected_bins as f64) * 0.55).floor() as usize;
        if in_n >= min_in_bins.max(3) && out_v.len() >= 8 {
            let dk = median_of_slice(&out_v) - (in_sum / (in_n as f64));
            n_epochs_covered += 1;
            transit_times.push(tc);
            transit_depths.push(dk);
            contrib_weights.push(dk.max(0.0) * (in_n as f64));
            if dk > 0.25 * depth {
                n_transits_good += 1;
            }
            if dk < 0.15 * depth {
                n_transits_null += 1;
            }
            if k.rem_euclid(2) == 0 {
                even_vals.push(dk);
            } else {
                odd_vals.push(dk);
            }
            if let Some(sid) = nearest_seg
                && let Some(&(_, s0, s1)) = seg_bounds.iter().find(|&&(id, _, _)| id == sid)
            {
                let ed = (tc - s0).min(s1 - tc).max(0.0);
                if ed < min_edge_d {
                    min_edge_d = ed;
                }
            }
        }
    }

    if n_epochs_covered < 2 || n_transits_good < 2 {
        return None;
    }

    let tot_w: f64 = contrib_weights.iter().sum();
    let max_single_frac = if tot_w > 1e-12 {
        contrib_weights.iter().copied().fold(0.0_f64, f64::max) / tot_w
    } else {
        1.0
    };

    let odd_depth = if odd_vals.is_empty() {
        depth
    } else {
        median_of_slice(&odd_vals)
    };
    let even_depth = if even_vals.is_empty() {
        depth
    } else {
        median_of_slice(&even_vals)
    };
    let odd_even_ratio = (odd_depth - even_depth).abs() / depth.max(1e-9);

    // Phase-folded profile vetting: secondary eclipse, max off-phase dip, OOT flatness, pink SNR, U-shape.
    let mut in_core = Vec::new();
    let mut in_wing = Vec::new();
    let mut sec_vals = Vec::new();
    let mut oot_all = Vec::new();

    let n_pbin = 50usize;
    let mut pbins: Vec<Vec<f64>> = vec![Vec::new(); n_pbin];
    // Fine bins of width ~dur/2 across phase [-0.5, 0.5] for pink-noise SNR & off-phase secondary search.
    let n_box_bins = ((p / (0.5 * dur)).round() as usize).clamp(24, 600);
    let mut box_sum = vec![0.0_f64; n_box_bins];
    let mut box_cnt = vec![0usize; n_box_bins];

    for (&ti, &yi) in t.iter().zip(y.iter()) {
        let ph = wrapped_phase_days(ti, p, t0);
        let aph = ph.abs();
        if aph < 0.25 * dur {
            in_core.push(yi);
        } else if aph < 0.50 * dur {
            in_wing.push(yi);
        }
        if (aph - 0.5 * p).abs() <= half {
            sec_vals.push(yi);
        }
        if aph > 1.5 * dur {
            oot_all.push(yi);
        }
        let u = (ph / p + 0.5).clamp(0.0, 0.999_999);
        let bi = (u * (n_pbin as f64)) as usize;
        pbins[bi].push(yi);
        let bbi = (u * (n_box_bins as f64)) as usize;
        box_sum[bbi] += yi;
        box_cnt[bbi] += 1;
    }

    let oot_med = median_of_slice(&oot_all);
    let sec_depth = if sec_vals.len() >= 4 {
        oot_med - sec_vals.iter().sum::<f64>() / (sec_vals.len() as f64)
    } else {
        0.0
    };
    let sec_ratio = sec_depth / depth.max(1e-9);

    // Out-of-transit bin RMS (40-50 phase bins) and pink-noise SNR using duration-matched OOT boxes.
    let mut oot_bin_meds = Vec::new();
    for (k, bin) in pbins.iter().enumerate() {
        let ph_center = ((k as f64 + 0.5) / (n_pbin as f64) - 0.5).abs() * p;
        if ph_center > 1.5 * dur && bin.len() >= 4 {
            oot_bin_meds.push(median_of_slice(bin));
        }
    }
    let oot_flat = if oot_bin_meds.len() >= 8 {
        let m = oot_bin_meds.iter().sum::<f64>() / (oot_bin_meds.len() as f64);
        let v = oot_bin_meds.iter().map(|&x| (x - m) * (x - m)).sum::<f64>()
            / (oot_bin_meds.len() as f64);
        v.sqrt() / depth.max(1e-9)
    } else {
        1.0
    };

    // Duration-matched OOT sliding means (2 consecutive half-dur bins).
    let mut oot_box_depths = Vec::new();
    let mut max_off_phase_dip = 0.0_f64;
    for k in 0..n_box_bins {
        let k2 = (k + 1) % n_box_bins;
        let ph_center = ((k as f64 + 1.0) / (n_box_bins as f64) - 0.5).abs() * p;
        if ph_center <= 1.5 * dur {
            continue;
        }
        let cnt = box_cnt[k] + box_cnt[k2];
        if cnt >= 4 {
            let mean_v = (box_sum[k] + box_sum[k2]) / (cnt as f64);
            let dip = oot_med - mean_v;
            oot_box_depths.push(dip);
            if dip > max_off_phase_dip {
                max_off_phase_dip = dip;
            }
        }
    }
    let sig_pink = mad_sigma(&oot_box_depths);
    let snr_phase = if sig_pink.is_finite() && sig_pink > 1e-9 {
        depth / sig_pink
    } else {
        snr_white
    };
    let max_off_phase_ratio = max_off_phase_dip / depth.max(1e-9);

    let core_dep = if in_core.len() >= 2 {
        oot_med - in_core.iter().sum::<f64>() / (in_core.len() as f64)
    } else {
        depth
    };
    let wing_dep = if in_wing.len() >= 2 {
        oot_med - in_wing.iter().sum::<f64>() / (in_wing.len() as f64)
    } else {
        0.0
    };
    let u_shape = if core_dep > 1e-9 {
        wing_dep / core_dep
    } else {
        0.0
    };

    let sin_amp = harmonic_amplitude(&t, &y, p);
    let sin_amp_ratio = sin_amp / depth.max(1e-9);

    let bkg_sig = aux_shift_sigma(&t, &bkg, p, t0, dur);
    let c1_sig = aux_shift_sigma(&t, &c1, p, t0, dur);
    let c2_sig = aux_shift_sigma(&t, &c2, p, t0, dur);

    Some(BlsCandidate {
        period: p,
        t0,
        dur_days: dur,
        dur_hours: dur * 24.0,
        depth,
        snr_white,
        snr_phase,
        sde,
        sde_robust,
        n_epochs_covered,
        n_transits_good,
        n_transits_null,
        max_single_frac,
        odd_depth,
        even_depth,
        odd_even_ratio,
        sec_depth,
        sec_ratio,
        max_off_phase_ratio,
        oot_flat,
        sin_amp_ratio,
        u_shape,
        bkg_sig,
        c1_sig,
        c2_sig,
        min_edge_d: if min_edge_d.is_finite() {
            min_edge_d
        } else {
            0.0
        },
        sig_flux: sig,
        n_points: n,
        span_days: span,
        detrend_mode,
        transit_times,
        transit_depths,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn recovers_synthetic_long_period_planet_across_3_sectors() {
        // Synthetic 81-day 3-sector TESS light curve with a P=26.35 d, 4000 ppm, 5h planet!
        let dt = 10.0 / 1440.0;
        let mut t = Vec::new();
        let mut y = Vec::new();
        let mut seg = Vec::new();
        let mut seed: u64 = 123_456_789;
        let p_true = 26.35;
        let t0_true = 11.4;
        let dur_true = 5.0 / 24.0;
        let depth_true = 0.004;

        for s in 0..3u32 {
            let base = (s as f64) * 27.5;
            for i in 0..3700 {
                let ti = base + (i as f64) * dt;
                // Deterministic pseudo-Gaussian noise (sigma ~ 0.0012).
                let mut g = 0.0;
                for _ in 0..6 {
                    seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
                    g += ((seed >> 33) as f64) / ((1u64 << 31) as f64) - 0.5;
                }
                let noise = g * 0.0017;
                let ph = wrapped_phase_days(ti, p_true, t0_true).abs();
                let tr = if ph <= 0.5 * dur_true {
                    -depth_true
                } else {
                    0.0
                };
                t.push(ti);
                y.push(noise + tr);
                seg.push(s);
            }
        }
        let zeros = vec![0.0; t.len()];
        let secs: Vec<u8> = seg.iter().map(|&s| (106 + s) as u8).collect();
        let band = SearchBand {
            p_min: 8.0,
            p_max: 45.0,
            oversample: 2.0,
            min_dur_days: 0.05,
            max_dur_days: 0.40,
        };
        let cand = search_and_vet(
            &t, &y, &zeros, &zeros, &zeros, &seg, &secs, band, "std", 8.0, 5.0,
        )
        .expect("should recover 26.35 d synthetic planet");
        assert!(
            (cand.period - p_true).abs() < 0.05,
            "expected P~{p_true}, got {}",
            cand.period
        );
        assert!(cand.n_transits_good >= 3);
        assert!(cand.snr_phase > 8.0);
        assert!(cand.u_shape > 0.7);
    }

    #[test]
    fn semicoherent_recovers_faint_short_period_planet_across_3_sectors() {
        let dt = 10.0 / 1440.0;
        let mut t = Vec::new();
        let mut y = Vec::new();
        let mut seg = Vec::new();
        let mut secs = Vec::new();
        let mut seed: u64 = 987_654_321;
        let p_true = 2.345;
        let t0_true = 1.1;
        let dur_true = 1.6 / 24.0;
        let depth_true = 0.0014;

        for s in 0..3u32 {
            let base = (s as f64) * 27.5;
            for i in 0..3600 {
                let ti = base + (i as f64) * dt;
                let mut g = 0.0;
                for _ in 0..6 {
                    seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
                    g += ((seed >> 33) as f64) / ((1u64 << 31) as f64) - 0.5;
                }
                let noise = g * 0.0014;
                let ph = wrapped_phase_days(ti, p_true, t0_true).abs();
                let tr = if ph <= 0.5 * dur_true {
                    -depth_true
                } else {
                    0.0
                };
                t.push(ti);
                y.push(noise + tr);
                seg.push(s);
                secs.push((106 + s) as u8);
            }
        }
        let zeros = vec![0.0; t.len()];
        let band = SearchBand {
            p_min: 0.6,
            p_max: 8.5,
            oversample: 1.6,
            min_dur_days: 0.025,
            max_dur_days: 0.25,
        };
        let cand = search_and_vet(
            &t, &y, &zeros, &zeros, &zeros, &seg, &secs, band, "std", 8.5, 5.5,
        )
        .expect("should recover faint 2.345 d super-Earth across 3 sectors");
        assert!(
            (cand.period - p_true).abs() < 0.005,
            "expected P~{p_true}, got {}",
            cand.period
        );
        assert!(cand.snr_white > 12.0);
    }
}
