"""Ephemeris fit, odd/even, secondary eclipse and phase-fold for a periodic candidate.

Usage: python -I fold.py <raw_dir> <tic> <P_guess> <T0_guess> <dur_h> <out_png>
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
import numpy as np
from scipy.optimize import minimize
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from multisector import load  # noqa: E402  (reuses loader; argv-safe below)

raw = Path(sys.argv[1]); tic = int(sys.argv[2])
P0, T00, dur_h = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
out_png = sys.argv[6]


def detrend_local(t, f, centers, dur_d):
    """Fit a quadratic to out-of-transit data within +-0.75 d of each transit."""
    pieces = []
    for tc in centers:
        w = np.abs(t - tc) < 0.75
        if w.sum() < 20:
            continue
        oot = w & (np.abs(t - tc) > 0.75 * dur_d)
        if oot.sum() < 15:
            continue
        c = np.polyfit(t[oot] - tc, f[oot], 2)
        pieces.append((tc, t[w], f[w] / np.polyval(c, t[w] - tc)))
    return pieces


def trap(t, tc, depth, T14, T12):
    x = np.abs(t - tc)
    m = np.ones_like(t)
    full = x <= T14 / 2 - T12
    ing = (x > T14 / 2 - T12) & (x < T14 / 2)
    m[full] = 1 - depth
    m[ing] = 1 - depth * (T14 / 2 - x[ing]) / T12
    return m


files = sorted(p for p in raw.glob(f"*{tic}*") if p.suffix == ".fits")
data = []
for p in files:
    try:
        t, f, kind, sector = load(p)
    except Exception:
        continue
    if "tess-spoc" in p.name and any(("s%04d" % sector) in q.name and q.name.startswith("tess20") for q in files):
        continue  # prefer 2-min SPOC over TESS-SPOC FFI for same sector
    if "qlp" in p.name and any(("s%04d" % sector) in q.name and not "qlp" in q.name for q in files):
        continue
    data.append((sector, kind, p.name, t, f))
print(f"TIC {tic}: using", [(d[0], d[1]) for d in data])

dur = dur_h / 24
# predicted epochs with data
epochs = []
for sector, kind, name, t, f in data:
    n0 = int(np.floor((t.min() - T00) / P0)); n1 = int(np.ceil((t.max() - T00) / P0))
    for n in range(n0, n1 + 1):
        tc = T00 + n * P0
        cov = np.sum(np.abs(t - tc) < dur / 2) / max(1, dur / np.median(np.diff(t)))
        if cov > 0.3:
            epochs.append((n, tc, sector, kind, t, f, cov))

# individual transit times: fit trapezoid with shared shape
res = []
for n, tc, sector, kind, t, f, cov in epochs:
    pcs = detrend_local(t, f, [tc], dur)
    if not pcs:
        continue
    _, tt, ff = pcs[0]
    def nll(x):
        m = trap(tt, x[0], x[1], dur, dur * 0.2)
        return np.sum((ff - m) ** 2)
    grid = np.linspace(tc - 0.3, tc + 0.3, 241)
    chi = [nll([g, max(1e-4, 1 - np.median(ff[np.abs(tt - g) < dur / 3])) if np.any(np.abs(tt - g) < dur / 3) else 1e-4]) for g in grid]
    g0 = grid[int(np.argmin(chi))]
    d0 = max(1e-4, 1 - np.median(ff[np.abs(tt - g0) < dur / 3]))
    sol = minimize(nll, [g0, d0], method="Nelder-Mead")
    sig = 1.4826 * np.median(np.abs(ff[np.abs(tt - sol.x[0]) > dur] - 1))
    nin = np.sum(np.abs(tt - sol.x[0]) < dur / 2)
    snr = sol.x[1] / sig * np.sqrt(max(nin, 1))
    # timing error via bootstrap-free estimate: duration/ SNR scaling
    terr = (dur * 0.2) / max(snr, 1) * 2
    res.append((n, sol.x[0], terr, sol.x[1], snr, sector, kind, cov))
    print(f"  n={n:4d} S{sector:3d} {kind:6s} cov={cov:.2f} tc={sol.x[0]:.4f} ±{terr:.4f} depth={sol.x[1]*1e6:6.0f}ppm snr={snr:5.1f}")

good = [r for r in res if r[4] > 4]
n = np.array([r[0] for r in good]); tcs = np.array([r[1] for r in good]); te = np.array([r[2] for r in good])
A = np.vstack([np.ones_like(n), n]).T
W = np.diag(1 / te ** 2)
cov = np.linalg.inv(A.T @ W @ A)
T0, P = cov @ A.T @ W @ tcs
eT0, eP = np.sqrt(np.diag(cov))
o_c = (tcs - (T0 + n * P)) * 24 * 60
print(f"Ephemeris: P = {P:.5f} ± {eP:.5f} d ; T0 = {T0:.4f} ± {eT0:.4f} BTJD ; O-C rms = {np.std(o_c):.1f} min")
print("  O-C [min]:", np.round(o_c, 1))
dep = np.array([r[3] for r in good])
odd = dep[n % 2 == 1]; even = dep[n % 2 == 0]
print(f"  odd depth {np.mean(odd)*1e6:.0f}±{np.std(odd)*1e6/np.sqrt(max(len(odd),1)):.0f} (n={len(odd)}), "
      f"even {np.mean(even)*1e6:.0f}±{np.std(even)*1e6/np.sqrt(max(len(even),1)):.0f} (n={len(even)})")

# fold everything (locally detrended around transits + secondary at phase 0.5)
allt, allf = [], []
sect, secf = [], []
for sector, kind, name, t, f in data:
    nn = np.arange(int(np.floor((t.min() - T0) / P)) - 1, int(np.ceil((t.max() - T0) / P)) + 2)
    for tc, tt, ff in detrend_local(t, f, T0 + nn * P, dur):
        allt.append(tt - tc); allf.append(ff)
    for tc, tt, ff in detrend_local(t, f, T0 + (nn + 0.5) * P, dur):
        sect.append(tt - tc); secf.append(ff)
allt = np.concatenate(allt); allf = np.concatenate(allf)
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ax[0].plot(allt * 24, (allf - 1) * 1e3, ".", ms=1.5, color="0.6")
bins = np.arange(-18, 18.01, 0.5)
idx = np.digitize(allt * 24, bins)
bm = [np.median(allf[idx == i]) for i in range(1, len(bins))]
ax[0].plot(bins[:-1] + 0.25, (np.array(bm) - 1) * 1e3, "o-", color="k", ms=3)
ax[0].set_xlim(-18, 18); ax[0].set_xlabel("hours from mid-transit"); ax[0].set_ylabel("ppt")
ax[0].set_title(f"TIC {tic}  P={P:.4f} d  ({len(good)} transits)", fontsize=9)
if sect:
    sect = np.concatenate(sect); secf = np.concatenate(secf)
    idx2 = np.digitize(sect * 24, bins)
    bm2 = [np.median(secf[idx2 == i]) if np.any(idx2 == i) else np.nan for i in range(1, len(bins))]
    ax[1].plot(sect * 24, (secf - 1) * 1e3, ".", ms=1.5, color="0.6")
    ax[1].plot(bins[:-1] + 0.25, (np.array(bm2) - 1) * 1e3, "o-", color="k", ms=3)
    inn = np.abs(sect) < dur / 2
    sec_depth = 1 - np.mean(secf[inn]) if inn.sum() else np.nan
    sec_err = np.std(secf[~inn]) / np.sqrt(max(inn.sum(), 1))
    print(f"  secondary @0.5: depth {sec_depth*1e6:.0f} ± {sec_err*1e6:.0f} ppm (n_in={inn.sum()})")
    ax[1].set_xlim(-18, 18); ax[1].set_title("phase 0.5 (secondary eclipse?)", fontsize=9)
    ax[1].set_ylim(ax[0].get_ylim())
fig.tight_layout(); fig.savefig(out_png, dpi=80)
