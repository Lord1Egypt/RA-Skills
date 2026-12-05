"""Search all available TESS sectors of a candidate for repeat events.

Usage: python -I multisector.py <out_dir> <tic:t_ev:dur_h:depth_ppm> [...]
Uses SPOC 2-min, TESS-SPOC FFI and QLP light curves from MAST.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")

import numpy as np
from astropy.io import fits
from astroquery.mast import Observations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import hunt

out = Path(sys.argv[1]) if __name__ == "__main__" else Path(".")
if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True); (out / "raw").mkdir(exist_ok=True)
raw = out / "raw"


def load(path):
    with fits.open(path, memmap=False) as h:
        d = h[1].data
        cols = d.columns.names
        t = np.array(d["TIME"], float)
        if "PDCSAP_FLUX" in cols:
            f = np.array(d["PDCSAP_FLUX"], float); kind = "PDCSAP"
        elif "KSPSAP_FLUX" in cols:
            f = np.array(d["KSPSAP_FLUX"], float); kind = "KSPSAP"
        else:
            f = np.array(d["SAP_FLUX"], float); kind = "SAP"
        q = np.array(d["QUALITY"]) if "QUALITY" in cols else np.zeros_like(t, int)
        sector = h[0].header.get("SECTOR")
    m = np.isfinite(t) & np.isfinite(f) & (q == 0)
    return t[m], f[m] / np.nanmedian(f[m]), kind, sector


def analyse(t, f):
    cad = np.median(np.diff(t))
    old = hunt.BIN_D
    hunt.BIN_D = max(10 / 1440, cad * 1.01)
    idx = np.floor((t - t[0]) / hunt.BIN_D).astype(int)
    n = np.bincount(idx); k = n >= 1
    tb = np.bincount(idx, weights=t)[k] / n[k]
    fb = np.bincount(idx, weights=f)[k] / n[k]
    trend, seg = hunt.detrend(tb, fb)
    r = fb / trend - 1
    sig = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))
    hunt.MAX_EVENTS = 6
    evs = hunt.box_search(tb, r, seg, sig)
    hunt.BIN_D = old
    return tb, r, sig, evs


for spec in (sys.argv[2:] if __name__ == "__main__" else []):
    tic, tev, dur, dep = spec.split(":")
    tic, tev, dur, dep = int(tic), float(tev), float(dur), float(dep) * 1e-6
    obs = Observations.query_criteria(obs_collection=["TESS", "HLSP"], target_name=[str(tic), f"TIC {tic}"],
                                      dataproduct_type="timeseries",
                                      provenance_name=["SPOC", "TESS-SPOC", "QLP"])
    prods = Observations.get_product_list(obs)
    sel = [p for p in prods if str(p["productFilename"]).endswith(("_lc.fits", "llc.fits"))
           and "fast" not in str(p["productFilename"])]
    print(f"\n=== TIC {tic}: event t={tev} dur={dur}h depth={dep*1e6:.0f}ppm; {len(sel)} LC files", flush=True)
    panels = []
    for p in sel:
        dest = raw / str(p["productFilename"])
        if not dest.exists():
            Observations.download_file(p["dataURI"], local_path=str(dest))
        try:
            t, f, kind, sector = load(dest)
            if len(t) < 300:
                continue
            tb, r, sig, evs = analyse(t, f)
        except Exception as e:
            print("  fail", p["productFilename"], repr(e)[:120]); continue
        hits = [e for e in evs if e["snr_red"] > 5 and 0.35 * dep < e["depth"] < 2.5 * dep
                and 0.4 * dur <= e["dur_h"] <= 2.5 * dur]
        print(f"  S{sector:>3} {kind:6s} {p['productFilename'][:55]:55s} sig={sig*1e6:6.0f}ppm "
              f"hits: " + ", ".join(f"t={e['t']:.3f} {e['dur_h']}h {e['depth']*1e6:.0f}ppm snr={e['snr_red']:.1f}" for e in hits),
              flush=True)
        panels.append((sector, kind, tb, r, hits))
    if panels:
        fig, axs = plt.subplots(len(panels), 1, figsize=(12, 2.0 * len(panels)), squeeze=False)
        for ax, (sector, kind, tb, r, hits) in zip(axs[:, 0], sorted(panels, key=lambda x: (x[0], x[1]))):
            ax.plot(tb, r * 1e3, ".", ms=1, color="k")
            for e in hits:
                ax.axvline(e["t"], color="r", alpha=0.4)
            if tb[0] - 1 < tev < tb[-1] + 1:
                ax.axvline(tev, color="b", alpha=0.4)
            ax.set_ylim(-4 * dep * 1e3, 2.5 * dep * 1e3)
            ax.text(0.01, 0.85, f"S{sector} {kind}", transform=ax.transAxes, fontsize=8)
        fig.tight_layout(); fig.savefig(out / f"multi_{tic}.png", dpi=70); plt.close(fig)
