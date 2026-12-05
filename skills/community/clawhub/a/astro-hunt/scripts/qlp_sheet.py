"""Inspection sheets for QLP candidates.
Usage: python -I qlp_sheet.py <sNNNN> <out.png> tic:t1,t2 [tic:t ...]
Downloads the QLP light curve (cache: $ASTRO_HUNT_HOME/results/qlp_<sector>/lc/), plots the full
SYS_RM and SAP curves, and a +/-1.2 d zoom of each event with background and centroids."""
import os
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from astropy.io import fits
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qlp_hunt as Q  # noqa: E402

sector, out = sys.argv[1], sys.argv[2]
items = []
for a in sys.argv[3:]:
    tic, ts = a.split(":")
    items.append((int(tic), [float(x) for x in ts.split(",") if x]))
cache = Path(os.environ.get("ASTRO_HUNT_HOME", ".")).resolve() / "results" / f"qlp_{sector}" / "lc"
cache.mkdir(parents=True, exist_ok=True)
fig, axs = plt.subplots(len(items), 3, figsize=(20, 2.7 * len(items)), gridspec_kw=dict(width_ratios=[3, 1.2, 1.2]))
axs = np.atleast_2d(axs)
for (tic, tev), (a, b, c) in zip(items, axs):
    url = Q.qlp_url(tic, sector)
    p = cache / url.split("/")[-1]
    if not p.exists():
        try:
            Q.download(url, p)
        except Exception as e:  # noqa: BLE001
            a.set_title(f"TIC {tic}: {e}")
            continue
    with fits.open(p) as h:
        d = h[1].data
        hd = h[0].header
        t = np.array(d["TIME"], float); q = np.array(d["QUALITY"])
        fs = np.array(d["SYS_RM_FLUX"], float); fa = np.array(d["SAP_FLUX"], float)
        bk = np.array(d["SAP_BKG"], float); x = np.array(d["SAP_X"], float); y = np.array(d["SAP_Y"], float)
    m = np.isfinite(t) & np.isfinite(fs) & (q == 0)
    t, fs, fa, bk, x, y = t[m], fs[m], fa[m], bk[m], x[m], y[m]
    fs = fs / np.nanmedian(fs); fa = fa / np.nanmedian(fa)
    a.plot(t, fa - 1 + 0.0, ".", ms=1, color="0.6", label="SAP")
    a.plot(t, fs - 1, ".", ms=1.2, color="k", label="SYS_RM")
    for te in tev:
        a.axvline(te, color="r", alpha=0.35)
    a.set_title(f"TIC {tic} {sector} T={hd.get('TESSMAG')} Teff={hd.get('TEFF')} R={hd.get('RADIUS')}", fontsize=9)
    lo, hi = np.nanpercentile(fs - 1, [0.3, 99.7])
    a.set_ylim(min(lo, -0.002) * 1.4, max(hi, 0.002) * 1.4)
    for ax, te in zip((b, c), (tev + [None])[:2]):
        if te is None:
            ax.axis("off"); continue
        w = np.abs(t - te) < 1.2
        if w.sum() < 5:
            continue
        base = np.nanmedian(fs[w & (np.abs(t - te) > 0.4)]) if np.any(w & (np.abs(t - te) > 0.4)) else 1
        ax.plot(t[w] - te, (fs[w] / base - 1) * 1e3, ".", ms=3, color="k")
        ax.plot(t[w] - te, (fa[w] / np.nanmedian(fa[w]) - 1) * 1e3, ".", ms=1.5, color="0.6")
        yl = ax.get_ylim()
        for arr, col in ((bk, "tab:orange"), (x, "tab:blue"), (y, "tab:green")):
            z = arr[w]
            z = (z - np.nanmedian(z)) / (np.nanstd(z) + 1e-12)
            ax.plot(t[w] - te, yl[0] + (z + 3) / 6 * 0.3 * (yl[1] - yl[0]), "-", lw=0.6, color=col)
        ax.set_title(f"t={te:.2f} (ppt)", fontsize=8)
fig.tight_layout()
fig.savefig(out, dpi=72)
print(out)
