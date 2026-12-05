"""Independent per-transit timing with a common trapezoid template (TTV test).
Usage: python -I verify_ttv.py <raw_dir> <P> <T0_btjd> [col=PDCSAP_FLUX] [block_epoch_min]
<raw_dir> holds SPOC 2-min *_lc.fits files of ONE target. Errors per transit = max(red-noise
scaled delta-chi2=1, prayer-bead). Prints the linear-ephemeris chi2/dof and O-C per transit.
If block_epoch_min is given, also fits a period using only epochs >= that value (e.g. the latest
year of data) and back-predicts the earliest epochs: the quickest way to expose period aliases."""
import glob, sys, warnings
import numpy as np
from astropy.io import fits
warnings.filterwarnings("ignore")
raw, P, T0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
col = sys.argv[4] if len(sys.argv) > 4 else "PDCSAP_FLUX"
W = 0.9  # half window (d)


def trap(t, tc, T14, tau, d):
    x = np.abs(t - tc)
    y = np.zeros_like(t)
    full = x <= T14 / 2 - tau
    edge = (x > T14 / 2 - tau) & (x < T14 / 2)
    y[full] = d
    y[edge] = d * (T14 / 2 - x[edge]) / tau
    return -y


segs = []
for fn in sorted(glob.glob(raw + "/tess20*-s0*_lc.fits")):
    h = fits.open(fn)
    sec = h[0].header["SECTOR"]
    dd = h[1].data
    t, f, q = dd["TIME"], dd[col], dd["QUALITY"]
    k = np.isfinite(t) & np.isfinite(f) & (q == 0)
    t, f = t[k], f[k] / np.nanmedian(f[k])
    n0, n1 = int(np.ceil((t.min() - T0) / P)), int(np.floor((t.max() - T0) / P))
    for n in range(n0, n1 + 1):
        tp = T0 + n * P
        m = np.abs(t - tp) < W + 0.15
        cov = np.abs(t[m] - tp) < 0.2
        segs.append(dict(sec=sec, n=n, t=t[m], f=f[m], tp=tp, npts=int(m.sum()), ncore=int(cov.sum())))
for s in segs:
    print(f"S{s['sec']} n={s['n']} pred={s['tp']:.3f} pts={s['npts']} core={s['ncore']}")
segs = [s for s in segs if s["npts"] > 500 and s["ncore"] > 60]


def fit_one(s, tc, T14, tau, d, ret_resid=False):
    t, f = s["t"], s["f"]
    m = trap(t, tc, T14, tau, d)
    X = np.column_stack([np.ones_like(t), t - s["tp"], (t - s["tp"]) ** 2])
    c, *_ = np.linalg.lstsq(X, f / (1 + m), rcond=None)
    model = (X @ c) * (1 + m)
    r = f - model
    return (r if ret_resid else float(np.sum(r ** 2)))


# initial times: grid with nominal shape
T14, tau, d = 7.8 / 24, 0.03, 4.4e-4
tcs = {}
for it in range(3):
    for s in segs:
        grid = s["tp"] + np.arange(-0.35, 0.35, 0.0007)
        if it > 0:
            grid = tcs[s["n"]] + np.arange(-0.12, 0.12, 0.0003)
        chi = np.array([fit_one(s, g, T14, tau, d) for g in grid])
        tcs[s["n"]] = float(grid[np.argmin(chi)])
    # refit shape on stacked data aligned at fitted tcs (all events)
    best = None
    for T14_ in np.arange(6.0, 9.6, 0.2) / 24:
        for tau_ in (0.01, 0.02, 0.03, 0.045, 0.06):
            for d_ in np.arange(3.0e-4, 6.01e-4, 0.2e-4):
                c2 = sum(fit_one(s, tcs[s["n"]], T14_, tau_, d_) for s in segs)
                if best is None or c2 < best[0]:
                    best = (c2, T14_, tau_, d_)
    _, T14, tau, d = best
print(f"shape: T14={T14*24:.2f} h tau={tau*24*60:.0f} min depth={d*1e6:.0f} ppm")

rows = []
for s in segs:
    grid = tcs[s["n"]] + np.arange(-0.1, 0.1, 0.0002)
    chi = np.array([fit_one(s, g, T14, tau, d) for g in grid])
    r = fit_one(s, tcs[s["n"]], T14, tau, d, ret_resid=True)
    sig2 = np.var(r)
    # red noise beta: binned rms vs white expectation at ~1 h
    nb = 30
    rb = r[: len(r) // nb * nb].reshape(-1, nb).mean(1)
    beta = max(1.0, np.std(rb) / (np.std(r) / np.sqrt(nb)))
    dchi = (chi - chi.min()) / sig2
    ok = grid[dchi <= 1.0]
    err = (ok.max() - ok.min()) / 2 * beta
    # prayer-bead
    model = s["f"] - r
    pb = []
    for sh in range(0, len(r), max(1, len(r) // 40)):
        ff = model + np.roll(r, sh)
        ss = dict(s, f=ff)
        g2 = tcs[s["n"]] + np.arange(-0.08, 0.08, 0.0005)
        pb.append(g2[np.argmin([fit_one(ss, g, T14, tau, d) for g in g2])])
    err_pb = float(np.std(pb))
    # depth free at best tc
    dgrid = np.arange(0, 9e-4, 2e-5)
    dep = dgrid[np.argmin([fit_one(s, tcs[s['n']], T14, tau, dd_) for dd_ in dgrid])]
    rows.append((s["sec"], s["n"], tcs[s["n"]], max(err, err_pb), err, err_pb, beta, dep))

n = np.array([r[1] for r in rows]); tc = np.array([r[2] for r in rows]); e = np.array([r[3] for r in rows])
A = np.column_stack([np.ones_like(n), n]); w = 1 / e ** 2
cf = np.linalg.solve(A.T @ (A * w[:, None]), A.T @ (w * tc))
oc = tc - A @ cf
chi2 = float(np.sum((oc / e) ** 2))
print(f"linear: T0={cf[0]:.5f} P={cf[1]:.6f} chi2={chi2:.1f} dof={len(n)-2}")
for r, o in zip(rows, oc):
    print(f"S{r[0]:>3} n={r[1]:>3} tc={r[2]:.5f} err={r[3]*1440:5.1f} min (dchi {r[4]*1440:.1f}, pb {r[5]*1440:.1f}, beta {r[6]:.2f}) "
          f"depth={r[7]*1e6:.0f} ppm  O-C={o*1440:+7.1f} min ({o/r[3]:+.1f} sig)")
# optional: period from the latest block only, back-predicted to the earliest epochs
if len(sys.argv) > 5:
    nmin = int(sys.argv[5])
    mb = n >= nmin
    if mb.sum() >= 2:
        pb_ = np.polyfit(n[mb], tc[mb], 1)
        early = ", ".join(f"n={k}: {np.polyval(pb_, k):.4f} (obs {t:.4f})" for k, t in zip(n[~mb], tc[~mb]))
        print(f"block (n>={nmin}) P={pb_[0]:.5f}; back-predicted {early}")
