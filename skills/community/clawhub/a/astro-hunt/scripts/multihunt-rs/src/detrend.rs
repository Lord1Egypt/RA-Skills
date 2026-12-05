use std::path::Path;

use anyhow::Result;

use crate::npz::load_npz;

const GAP_DAYS: f64 = 0.20;

/// Stitched multi-sector light curve with standardized diagnostics.
pub struct StitchedCurve {
    pub t: Vec<f64>,
    pub r_std: Vec<f64>,
    pub f_raw: Vec<f64>,
    pub bkg_z: Vec<f64>,
    pub c1_z: Vec<f64>,
    pub c2_z: Vec<f64>,
    pub seg_id: Vec<u32>,
    pub sector_idx: Vec<u8>,
}

pub fn median_of_slice(vals: &[f64]) -> f64 {
    let mut v: Vec<f64> = vals.iter().copied().filter(|x| x.is_finite()).collect();
    if v.is_empty() {
        return f64::NAN;
    }
    let mid = v.len() / 2;
    let (_, &mut m, _) = v.select_nth_unstable_by(mid, f64::total_cmp);
    if v.len().is_multiple_of(2) {
        let (_, &mut m2, _) = v.select_nth_unstable_by(mid - 1, f64::total_cmp);
        0.5 * (m + m2)
    } else {
        m
    }
}

pub fn mad_sigma(vals: &[f64]) -> f64 {
    let med = median_of_slice(vals);
    if !med.is_finite() {
        return f64::NAN;
    }
    let devs: Vec<f64> = vals
        .iter()
        .copied()
        .filter(|x| x.is_finite())
        .map(|x| (x - med).abs())
        .collect();
    if devs.len() < 10 {
        return f64::NAN;
    }
    1.4826 * median_of_slice(&devs)
}

fn standardize_sector(vals: &[f64]) -> Vec<f64> {
    let med = median_of_slice(vals);
    let sig = mad_sigma(vals);
    let scale = if sig.is_finite() && sig > 1e-12 {
        sig
    } else {
        1.0
    };
    vals.iter()
        .map(|&x| {
            if x.is_finite() {
                (x - med) / scale
            } else {
                f64::NAN
            }
        })
        .collect()
}

/// Loads and stitches one or more sector `.npz` files for a single TIC.
pub fn load_and_stitch(sector_files: &[(u8, &Path)]) -> Result<StitchedCurve> {
    struct Point {
        t: f64,
        r_std: f64,
        f_raw: f64,
        bkg_z: f64,
        c1_z: f64,
        c2_z: f64,
        sector_idx: u8,
    }

    let mut pts: Vec<Point> = Vec::new();
    for &(s_idx, path) in sector_files {
        let lc = load_npz(path)?;
        let n = lc.t.len();
        let mut r_raw = Vec::with_capacity(n);
        for i in 0..n {
            let tr = lc.trend[i];
            let f = lc.f[i];
            if lc.t[i].is_finite() && f.is_finite() && tr.is_finite() && tr.abs() > 1e-9 {
                r_raw.push(f / tr - 1.0);
            } else {
                r_raw.push(f64::NAN);
            }
        }
        let r_med = median_of_slice(&r_raw);
        let f_med = median_of_slice(&lc.f);
        let bkg_z = standardize_sector(&lc.bkg);
        let c1_z = standardize_sector(&lc.c1);
        let c2_z = standardize_sector(&lc.c2);

        for i in 0..n {
            let r = r_raw[i] - r_med;
            let fnrm = if f_med.is_finite() && f_med.abs() > 1e-9 {
                lc.f[i] / f_med
            } else {
                f64::NAN
            };
            if lc.t[i].is_finite() && r.is_finite() && fnrm.is_finite() {
                pts.push(Point {
                    t: lc.t[i],
                    r_std: r,
                    f_raw: fnrm,
                    bkg_z: bkg_z[i],
                    c1_z: c1_z[i],
                    c2_z: c2_z[i],
                    sector_idx: s_idx,
                });
            }
        }
    }

    pts.sort_by(|a, b| a.t.total_cmp(&b.t));

    let n = pts.len();
    let mut t = Vec::with_capacity(n);
    let mut r_std = Vec::with_capacity(n);
    let mut f_raw = Vec::with_capacity(n);
    let mut bkg_z = Vec::with_capacity(n);
    let mut c1_z = Vec::with_capacity(n);
    let mut c2_z = Vec::with_capacity(n);
    let mut seg_id = Vec::with_capacity(n);
    let mut sector_idx = Vec::with_capacity(n);

    let mut seg: u32 = 0;
    for (i, p) in pts.into_iter().enumerate() {
        if i > 0 && (p.t - t[i - 1]) > GAP_DAYS {
            seg += 1;
        }
        t.push(p.t);
        r_std.push(p.r_std);
        f_raw.push(p.f_raw);
        bkg_z.push(p.bkg_z);
        c1_z.push(p.c1_z);
        c2_z.push(p.c2_z);
        seg_id.push(seg);
        sector_idx.push(p.sector_idx);
    }

    Ok(StitchedCurve {
        t,
        r_std,
        f_raw,
        bkg_z,
        c1_z,
        c2_z,
        seg_id,
        sector_idx,
    })
}

/// Evaluates a local quadratic fit at `x = 0` via exact 3x3 normal equations.
fn local_quad_at_zero(xs: &[f64], ys: &[f64]) -> Option<f64> {
    if xs.len() < 7 {
        return None;
    }
    let mut s0 = 0.0_f64;
    let mut s1 = 0.0_f64;
    let mut s2 = 0.0_f64;
    let mut s3 = 0.0_f64;
    let mut s4 = 0.0_f64;
    let mut b0 = 0.0_f64;
    let mut b1 = 0.0_f64;
    let mut b2 = 0.0_f64;
    for (&x, &y) in xs.iter().zip(ys.iter()) {
        let x2 = x * x;
        s0 += 1.0;
        s1 += x;
        s2 += x2;
        s3 += x2 * x;
        s4 += x2 * x2;
        b0 += y;
        b1 += x * y;
        b2 += x2 * y;
    }
    let det = s0 * (s2 * s4 - s3 * s3) - s1 * (s1 * s4 - s2 * s3) + s2 * (s1 * s3 - s2 * s2);
    if det.abs() < 1e-18 {
        return None;
    }
    let num = b0 * (s2 * s4 - s3 * s3) - s1 * (b1 * s4 - b2 * s3) + s2 * (b1 * s3 - b2 * s2);
    Some(num / det)
}

/// Iterative sigma-clipped local-quadratic (Savitzky-Golay / LOESS) detrender per continuous segment.
/// Tracks curved starspot rotation cleanly while masking narrow dips so transit depth is preserved.
pub fn fast_detrend(t: &[f64], f: &[f64], seg_id: &[u32], window_days: f64) -> Vec<f64> {
    let n = t.len();
    let mut good = vec![true; n];
    let mut resid = vec![0.0; n];
    let half = 0.5 * window_days;

    let mut segs = Vec::new();
    let mut start = 0;
    while start < n {
        let s = seg_id[start];
        let mut end = start + 1;
        while end < n && seg_id[end] == s {
            end += 1;
        }
        segs.push((start, end));
        start = end;
    }

    let mut xs: Vec<f64> = Vec::with_capacity(128);
    let mut ys: Vec<f64> = Vec::with_capacity(128);
    for _iter in 0..3 {
        for &(s0, s1) in &segs {
            let mut lo = s0;
            let mut hi = s0;
            for i in s0..s1 {
                let ti = t[i];
                while lo < s1 && t[lo] < ti - half {
                    lo += 1;
                }
                while hi < s1 && t[hi] <= ti + half {
                    hi += 1;
                }
                xs.clear();
                ys.clear();
                for j in lo..hi {
                    if good[j] && f[j].is_finite() {
                        xs.push(t[j] - ti);
                        ys.push(f[j]);
                    }
                }
                if let Some(trend) = local_quad_at_zero(&xs, &ys)
                    && trend.abs() > 1e-9
                {
                    resid[i] = f[i] / trend - 1.0;
                } else {
                    resid[i] = f64::NAN;
                }
            }
        }
        let sig = mad_sigma(&resid);
        if !sig.is_finite() || sig <= 1e-12 {
            break;
        }
        for i in 0..n {
            good[i] = resid[i].is_finite() && resid[i] > -2.5 * sig && resid[i] < 3.0 * sig;
        }
    }
    resid
}

/// Clips upward flares above `+flare_sigma * mad` (sets them to `f64::NAN`),
/// masks `edge_trim_days` around every continuous segment boundary (kills TESS orbit-edge ramps),
/// and masks high scattered-light background spikes (`bkg_z > bkg_z_max`).
pub fn sanitize_for_bls(
    t: &[f64],
    r: &[f64],
    bkg_z: &[f64],
    seg_id: &[u32],
    flare_sigma: f64,
    edge_trim_days: f64,
    bkg_z_max: f64,
) -> Vec<f64> {
    let n = t.len();
    let mut out = r.to_vec();

    // 1. Mask segment edges (TESS downlink / orbit / momentum-dump ramps).
    let mut start = 0;
    while start < n {
        let s = seg_id[start];
        let mut end = start + 1;
        while end < n && seg_id[end] == s {
            end += 1;
        }
        let t_lo = t[start] + edge_trim_days;
        let t_hi = t[end - 1] - edge_trim_days;
        for i in start..end {
            if t[i] < t_lo || t[i] > t_hi {
                out[i] = f64::NAN;
            }
        }
        start = end;
    }

    // 2. Mask high scattered-light background spikes.
    for i in 0..n {
        if bkg_z[i].is_finite() && bkg_z[i] > bkg_z_max {
            out[i] = f64::NAN;
        }
    }

    // 3. Clip upward flares so they do not pull out-of-transit baselines up.
    let sig = mad_sigma(&out);
    if sig.is_finite() && sig > 0.0 {
        let thresh = flare_sigma * sig;
        for v in &mut out {
            if !v.is_finite() || *v > thresh {
                *v = f64::NAN;
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fast_detrend_removes_fast_rotation_and_preserves_transit() {
        let n = 1500;
        let t: Vec<f64> = (0..n).map(|i| i as f64 * (10.0 / 1440.0)).collect();
        let seg = vec![0u32; n];
        let mut f = Vec::with_capacity(n);
        for &ti in &t {
            // 1.2-day 2% sinusoidal starspot modulation + 0.5% 1.2h transit every 2.0 days.
            let spot = 1.0 + 0.02 * (2.0 * std::f64::consts::PI * ti / 1.2).sin();
            let ph = ((ti - 0.5 + 1.0) % 2.0) - 1.0;
            let tr = if ph.abs() < 0.025 { -0.005 } else { 0.0 };
            f.push(spot + tr);
        }
        let r = fast_detrend(&t, &f, &seg, 0.35);
        let sig = mad_sigma(&r);
        assert!(sig < 0.002, "expected rotation flattened, got sig={sig}");
        // Check transit at t=2.5 is still clearly negative.
        let idx = t.iter().position(|&x| (x - 2.5).abs() < 0.004).unwrap();
        assert!(r[idx] < -0.0035, "transit attenuated too much: {}", r[idx]);
    }
}
