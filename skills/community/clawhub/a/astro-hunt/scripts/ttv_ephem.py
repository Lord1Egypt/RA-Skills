"""Per-transit mid-times with a fixed batman shape, then linear ephemeris.

Usage: python -I ttv_ephem.py <raw_dir> <tic> <P> <T0> <rp> <a> <b> <teff>
Each transit: free Tc, depth scale (dilution differs between pipelines) and a
local quadratic baseline. Errors from residual-bootstrap. Ephemeris errors are
inflated by sqrt(chi2_red) when > 1.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
import numpy as np
import batman
from scipy.optimize import least_squares
from multisector import load

raw = Path(sys.argv[1]); tic = int(sys.argv[2])
P, T0, rp, a, b, teff = map(float, sys.argv[3:9])
u = [0.40, 0.22] if teff > 5200 else [0.46, 0.20]
inc = np.degrees(np.arccos(b / a))
dur = P / np.pi * np.arcsin(np.sqrt((1 + rp) ** 2 - b ** 2) / (a * np.sin(np.radians(inc))))
print(f"T14 from shape = {dur*24:.2f} h")

files = sorted(p for p in raw.glob(f"*{tic}*") if p.suffix == ".fits")
chosen = {}
for p in files:
    try:
        t, f, kind, sector = load(p)
    except Exception:
        continue
    rank = 0 if p.name.startswith("tess20") else (1 if "tess-spoc" in p.name else 2)
    if sector not in chosen or rank < chosen[sector][0]:
        chosen[sector] = (rank, kind, t, f)

rows = []
rng = np.random.default_rng(1)
for sector, (rank, kind, t, f) in sorted(chosen.items()):
    cad = np.median(np.diff(t))
    for n in range(int(np.floor((t.min() - T0) / P)), int(np.ceil((t.max() - T0) / P)) + 1):
        tc0 = T0 + n * P
        w = np.abs(t - tc0) < 0.9
        if np.sum(np.abs(t[w] - tc0) < dur / 2) < max(5, 0.5 * dur / cad):
            continue
        tt, ff = t[w], f[w]
        prm = batman.TransitParams()
        prm.t0, prm.per, prm.rp, prm.a, prm.inc = tc0, P, rp, a, inc
        prm.ecc, prm.w, prm.u, prm.limb_dark = 0, 90, u, "quadratic"
        m = batman.TransitModel(prm, tt, supersample_factor=max(1, int(round(cad / (2 / 1440)))), exp_time=cad)

        def model(x):
            prm.t0 = x[0]
            lc = m.light_curve(prm)
            return (1 - x[1] * (1 - lc)) * np.polyval(x[2:5], tt - tc0)

        def res(x):
            return ff - model(x)

        best = None
        for dt in np.linspace(-0.08, 0.08, 9):
            r = least_squares(res, [tc0 + dt, 1.0, 0, 0, 1.0])
            if best is None or r.cost < best.cost:
                best = r
        resid = best.fun
        sig = np.std(resid)
        boots = []
        mdl = model(best.x)
        for _ in range(150):
            # residual-permutation in blocks to keep red noise
            k = rng.integers(0, len(resid))
            rr = np.roll(resid, k)
            fb = mdl + rr
            rb = least_squares(lambda x: fb - model(x), best.x)
            boots.append(rb.x[0])
        terr = np.std(boots)
        rows.append((n, best.x[0], terr, best.x[1], sector, kind))
        print(f"  S{sector:3d} {kind:6s} n={n:4d} Tc={best.x[0]:.5f} ± {terr:.5f} d (±{terr*1440:.1f} min) depth-scale={best.x[1]:.2f}")

n = np.array([r[0] for r in rows]); tc = np.array([r[1] for r in rows]); e = np.array([r[2] for r in rows])
nref = int(round(np.average(n, weights=1 / e ** 2)))
A = np.vstack([np.ones_like(n), n - nref]).T
W = np.diag(1 / e ** 2)
cov = np.linalg.inv(A.T @ W @ A)
sol = cov @ A.T @ W @ tc
oc = tc - A @ sol
chi2r = np.sum((oc / e) ** 2) / max(1, len(n) - 2)
cov *= max(1.0, chi2r)
eT, eP = np.sqrt(np.diag(cov))
print(f"Ephemeris (ref epoch n={nref}): Tc = {sol[0]:.5f} ± {eT:.5f} BTJD = BJD {sol[0]+2457000:.5f}; "
      f"P = {sol[1]:.6f} ± {eP:.6f} d; chi2_red = {chi2r:.2f}")
print("  O-C [min]:", np.round(oc * 1440, 1), " errs [min]:", np.round(e * 1440, 1))
