"""Period-alias test for a set of transit epochs separated by integer multiples of a base interval.

Usage: python -I aliases.py <raw_dir> <tic> <dT_base> <t_ref> <dur_h> <depth_ppm> <nmax>
For P = dT_base/n, predicts every transit inside each light curve, measures the
in-transit mean (local quadratic detrend) and rejects n if a covered transit is
absent at >3 sigma relative to the expected depth.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")
import numpy as np
from multisector import load

raw = Path(sys.argv[1]); tic = int(sys.argv[2]); dT = float(sys.argv[3]); tref = float(sys.argv[4])
dur = float(sys.argv[5]) / 24; dep = float(sys.argv[6]) * 1e-6; nmax = int(sys.argv[7])

lcs = []
for p in sorted(raw.glob(f"*{tic}*")):
    if p.suffix != ".fits":
        continue
    try:
        t, f, kind, sector = load(p)
    except Exception:
        continue
    lcs.append((sector, kind, p.name[:30], t, f))


def measure(t, f, tc):
    w = np.abs(t - tc) < 0.8
    inn = np.abs(t - tc) < dur * 0.4
    oot = w & (np.abs(t - tc) > dur * 0.8)
    if inn.sum() < 3 or oot.sum() < 15:
        return None
    # require coverage on both sides
    if np.sum(oot & (t < tc)) < 5 or np.sum(oot & (t > tc)) < 5:
        return None
    c = np.polyfit(t[oot] - tc, f[oot], 2)
    r = f / np.polyval(c, t - tc) - 1
    s = 1.4826 * np.median(np.abs(r[oot])) / np.sqrt(inn.sum())
    return -np.mean(r[inn]), s


allowed = []
for n in range(1, nmax + 1):
    P = dT / n
    verdicts = []
    rejected = False
    for sector, kind, name, t, f in lcs:
        k0 = int(np.floor((t.min() - tref) / P)); k1 = int(np.ceil((t.max() - tref) / P))
        for k in range(k0, k1 + 1):
            tc = tref + k * P
            if tc < t.min() or tc > t.max():
                continue
            mres = measure(t, f, tc)
            if mres is None:
                continue
            d, s = mres
            # a known epoch (multiple of the base interval) is expected to be present
            known = abs(((tc - tref) / dT) - round((tc - tref) / dT)) < 1e-3
            if not known and (dep - d) / s > 3 and d < dep / 2:
                rejected = True
                verdicts.append(f"S{sector}{kind[:3]} t={tc:.2f} d={d*1e6:.0f}±{s*1e6:.0f}")
    if not rejected:
        allowed.append(n)
        print(f"n={n:3d} P={P:9.3f} d  ALLOWED")
print("allowed n:", allowed)
print("allowed P [d]:", [round(dT / n, 2) for n in allowed])
