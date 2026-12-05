"""CCD-ensemble systematics test + zoom plot for candidates.

Usage: python -I ensemble.py <results_dir> <tic:t:dur_h> [...]
Median-stacks detrended residuals of quiet stars on the same camera/CCD around
the event time and overplots them on the candidate's residuals.
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res = Path(sys.argv[1])
rows = {}
for l in open(res / "results.jsonl"):
    j = json.loads(l)
    if j.get("status") == "ok":
        rows[j["tic"]] = j
outd = res / "vet" / "ensemble"
outd.mkdir(parents=True, exist_ok=True)

for spec in sys.argv[2:]:
    tic, tev, dur = spec.split(":")
    tic, tev, dur = int(tic), float(tev), float(dur)
    me = rows[tic]
    peers = [r for r in rows.values() if r["cam"] == me["cam"] and r["ccd"] == me["ccd"]
             and r["tic"] != tic and r["sig_bin"] < 2e-3 and (r.get("crowd") or 0) > 0.8]
    grid = np.arange(-1.0, 1.0, 10 / 1440)
    stack = []
    for r in peers[:400]:
        z = np.load(res / "binned" / f"{r['tic']}.npz")
        t, rr = z["t"], z["f"] / z["trend"] - 1
        w = np.abs(t - tev) < 1.05
        if w.sum() < 50:
            continue
        stack.append(np.interp(grid, t[w] - tev, rr[w] / r["sig_bin"], left=np.nan, right=np.nan))
    stack = np.array(stack)
    med = np.nanmedian(stack, axis=0)
    z = np.load(res / "binned" / f"{tic}.npz")
    t, rr = z["t"], z["f"] / z["trend"] - 1
    w = np.abs(t - tev) < 1.0
    inn = np.abs(grid) < dur / 48
    print(f"TIC {tic}: peers={len(stack)} ensemble in-event median = {np.nanmean(med[inn]):+.2f} sigma "
          f"(out: {np.nanstd(med[~inn]):.2f} sigma rms); target in-event = "
          f"{np.nanmean(rr[w][np.abs(t[w]-tev) < dur/48]) / me['sig_bin']:+.2f} sigma")
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot((t[w] - tev) * 24, rr[w] / me["sig_bin"], ".", ms=4, color="k", label=f"TIC {tic}")
    ax.plot(grid * 24, med * 5, "-", color="tab:red", lw=1.2, label=f"CCD ensemble median x5 (n={len(stack)})")
    ax.axvspan(-dur / 2, dur / 2, color="y", alpha=0.15)
    ax.set_xlabel("hours from event"); ax.set_ylabel("residual [sigma]"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(outd / f"ens_{tic}.png", dpi=80); plt.close(fig)
