"""Physical transit fit (batman) on SPOC 2-min PDCSAP around known transits.

Usage: python -I transit_fit.py <raw_dir> <tic> <P> <T0> <dur_h> <out_png> [teff]
Fits Tc, rp, a/R*, b (circular, quadratic LD fixed from Teff), with MCMC-lite
(emcee if installed, else least squares + covariance). Reports implied rho*.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
import numpy as np
import batman
from scipy.optimize import least_squares
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from multisector import load

raw = Path(sys.argv[1]); tic = int(sys.argv[2]); P = float(sys.argv[3]); T0 = float(sys.argv[4])
dur = float(sys.argv[5]) / 24; out_png = sys.argv[6]
teff = float(sys.argv[7]) if len(sys.argv) > 7 else 5600
u1, u2 = (0.40, 0.22) if teff > 5200 else (0.46, 0.20)

ts, fs, es = [], [], []
for p in sorted(raw.glob(f"tess20*{tic:016d}*_lc.fits")):
    t, f, kind, sector = load(p)
    nn = np.arange(int(np.floor((t.min() - T0) / P)), int(np.ceil((t.max() - T0) / P)) + 1)
    for n in nn:
        tc = T0 + n * P
        w = np.abs(t - tc) < 0.9
        oot = w & (np.abs(t - tc) > 0.7 * dur)
        if np.sum(np.abs(t[w] - tc) < dur / 2) < 50 or oot.sum() < 100:
            continue
        c = np.polyfit(t[oot] - tc, f[oot], 2)
        ff = f[w] / np.polyval(c, t[w] - tc)
        ts.append(t[w] - n * P); fs.append(ff)
        es.append(np.full(w.sum(), 1.4826 * np.median(np.abs(ff[np.abs(t[w] - tc) > 0.7 * dur] - 1))))
        print(f"  using S{sector} n={n}")
t = np.concatenate(ts); f = np.concatenate(fs); e = np.concatenate(es)

params = batman.TransitParams()
params.t0 = T0; params.per = P; params.rp = 0.08; params.a = 45; params.inc = 89.5
params.ecc = 0; params.w = 90; params.u = [u1, u2]; params.limb_dark = "quadratic"
m = batman.TransitModel(params, t, supersample_factor=3, exp_time=2 / 1440)


def mdl(x):
    tc, rp, a, b = x
    params.t0 = tc; params.rp = rp; params.a = a
    cosi = b / a
    params.inc = np.degrees(np.arccos(np.clip(cosi, 0, 1)))
    return m.light_curve(params)


def res(x):
    return (f - mdl(x)) / e


best = None
for b0 in (0.1, 0.4, 0.7, 0.85):
    r = least_squares(res, [T0, 0.08, 45, b0], bounds=([T0 - 0.1, 0.01, 3, 0], [T0 + 0.1, 0.4, 300, 1.2]))
    if best is None or r.cost < best.cost:
        best = r
x = best.x
J = best.jac; cov = np.linalg.inv(J.T @ J) * (2 * best.cost / (len(f) - 4))
err = np.sqrt(np.diag(cov))
rho = 3 * np.pi * x[2] ** 3 / (6.674e-8 * (P * 86400) ** 2) / 1.408  # in solar units
erho = rho * 3 * err[2] / x[2]
print(f"TIC {tic}: Tc={x[0]:.4f}±{err[0]:.4f}  Rp/R*={x[1]:.4f}±{err[1]:.4f}  a/R*={x[2]:.1f}±{err[2]:.1f}  b={x[3]:.2f}±{err[3]:.2f}")
print(f"  depth≈{x[1]**2*1e6:.0f} ppm ; implied rho* = {rho:.2f} ± {erho:.2f} rho_sun ; chi2/dof={2*best.cost/(len(f)-4):.2f}")
tt = np.linspace(-0.6, 0.6, 1000) + x[0]
m2 = batman.TransitModel(params, tt)
params.t0, params.rp, params.a = x[0], x[1], x[2]; params.inc = np.degrees(np.arccos(x[3] / x[2]))
fig, ax = plt.subplots(figsize=(8, 4))
ph = (t - x[0]) * 24
ax.plot(ph, (f - 1) * 1e3, ".", ms=1.5, color="0.65")
bins = np.arange(-14, 14.01, 0.33); idx = np.digitize(ph, bins)
ax.plot(bins[:-1] + 0.165, [(np.median(f[idx == i]) - 1) * 1e3 if np.any(idx == i) else np.nan for i in range(1, len(bins))], "o", color="k", ms=3)
ax.plot((tt - x[0]) * 24, (m2.light_curve(params) - 1) * 1e3, "-", color="tab:red")
ax.set_xlim(-14, 14); ax.set_xlabel("hours from mid-transit"); ax.set_ylabel("ppt")
ax.set_title(f"TIC {tic}  P={P:.5f} d  Rp/R*={x[1]:.3f}  b={x[3]:.2f}  rho*={rho:.2f}", fontsize=9)
fig.tight_layout(); fig.savefig(out_png, dpi=90)
