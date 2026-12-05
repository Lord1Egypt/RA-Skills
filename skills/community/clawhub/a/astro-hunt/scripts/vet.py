"""Vet hunt.py output: common-mode rejection, cuts, cross-match with TOI/TCE.

Usage: python -I vet.py <results_dir> <toi.csv> <tce.csv>
Writes candidates_*.csv and plots into <results_dir>/vet/.
"""
from __future__ import annotations

import csv
import re
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res_dir = Path(sys.argv[1])
toi_path, tce_path = Path(sys.argv[2]), Path(sys.argv[3])
out = res_dir / "vet"
out.mkdir(exist_ok=True)

_all = [json.loads(l) for l in open(res_dir / "results.jsonl")]
_by = {}
for _r in _all:
    _k = _r.get("tic") or _r.get("url")
    if _k not in _by or _r.get("status") == "ok":
        _by[_k] = _r
_ok_tics = {r["tic"] for r in _all if r.get("status") == "ok"}
rows = [r for k, r in _by.items() if not (r.get("status") == "error" and any(t for t in [k] if False))]
rows = [r for r in rows if not (r.get("status") == "error" and int(re.search(r"-(\d{16})-", r["url"]).group(1)) in _ok_tics)]
ok = [r for r in rows if r.get("status") == "ok"]
print(f"stars: {len(rows)} total, {len(ok)} ok, "
      f"{sum(r.get('status') == 'error' for r in rows)} errors, "
      f"{sum(r.get('status') == 'few_points' for r in rows)} few points")

# --- known objects -----------------------------------------------------------
toi_tics = defaultdict(list)
with open(toi_path) as fh:
    for r in csv.DictReader(fh):
        toi_tics[int(r["TIC ID"])].append(f'TOI-{r["TOI"]} {r["TFOPWG Disposition"] or r["TESS Disposition"]}')
tce = defaultdict(list)
with open(tce_path) as fh:
    lines = [l for l in fh if not l.startswith("#")]
for r in csv.DictReader(lines):
    tce[int(r["ticid"])].append(dict(P=float(r["tce_period"]), t0=float(r["tce_time0bt"]),
                                     dur_h=float(r["tce_duration"]), depth=float(r["tce_depth"]),
                                     snr=float(r["tce_model_snr"])))

# --- common-mode systematics ------------------------------------------------
BW = 0.1
evt_times = defaultdict(list)
for r in ok:
    for e in r["events"]:
        if e["snr_red"] > 5:
            evt_times[r["cam"]].append(e["t"])
bad_windows = defaultdict(set)
for cam, ts in evt_times.items():
    ts = np.array(ts)
    b = np.floor(ts / BW).astype(int)
    u, c = np.unique(b, return_counts=True)
    thr = max(5, np.median(c) + 6 * 1.4826 * np.median(np.abs(c - np.median(c))))
    for ub, cb in zip(u, c):
        if cb > thr:
            bad_windows[cam].update({ub - 1, ub, ub + 1})
    print(f"cam {cam}: {len(ts)} events>5, {sum(c > thr for c in c)} common-mode bins (thr {thr:.0f})")


def in_bad(cam, t):
    return int(np.floor(t / BW)) in bad_windows[cam]


def matches_tce(tic, t, tol_h=None):
    for c in tce.get(tic, []):
        ph = ((t - c["t0"]) / c["P"] + 0.5) % 1 - 0.5
        if abs(ph * c["P"]) * 24 < max(c["dur_h"], 2):
            return True
    return False


single, multi, periodic = [], [], []
for r in ok:
    evs = [e for e in r["events"] if not in_bad(r["cam"], e["t"])]
    if not evs:
        continue
    clean = [e for e in evs
             if e.get("edge_d", 0) > 0.25
             and abs(e.get("bkg_sig", 99)) < 4
             and max(abs(e.get("c1_sig", 99)), abs(e.get("c2_sig", 99))) < 5
             and e.get("frac_low", 0) > 0.5]
    strong = [e for e in clean if e["snr_red"] >= 8 and e["snr_white"] >= 10]
    known = toi_tics.get(r["tic"], [])
    base = dict(tic=r["tic"], tmag=r["tmag"], teff=r["teff"], rad=r["rad"], ra=r["ra"], dec=r["dec"],
                cam=r["cam"], ccd=r["ccd"], crowd=r["crowd"], sig_ppm=round(r["sig_bin"] * 1e6),
                bls_P=r.get("bls_P"), bls_sde=r.get("bls_sde"), bls_depth=r.get("bls_depth"),
                toi=";".join(known), n_tce=len(tce.get(r["tic"], [])))
    if len(strong) == 1:
        e = strong[0]
        # second-best event among all raw events (excluding the strong one)
        others = sorted([x["snr_red"] for x in r["events"] if abs(x["t"] - e["t"]) > 0.3], reverse=True)
        ratio = e["snr_red"] / max(others[0], 1) if others else 99
        single.append(dict(base, t=e["t"], dur_h=e["dur_h"], depth_ppm=round(e["depth"] * 1e6),
                           snr_red=round(e["snr_red"], 1), snr_white=round(e["snr_white"], 1),
                           ratio=round(ratio, 2), in_tce=matches_tce(r["tic"], e["t"]),
                           c_sig=round(max(abs(e["c1_sig"]), abs(e["c2_sig"])), 1),
                           bkg_sig=round(e["bkg_sig"], 1)))
    elif len(strong) >= 2:
        multi.append(dict(base, n=len(strong), times=";".join(f'{e["t"]:.3f}' for e in strong),
                          depths_ppm=";".join(str(round(e["depth"] * 1e6)) for e in strong),
                          snr=";".join(f'{e["snr_red"]:.1f}' for e in strong),
                          in_tce=all(matches_tce(r["tic"], e["t"]) for e in strong)))
    if (r.get("bls_sde") or 0) > 10 and not tce.get(r["tic"]) and not known:
        periodic.append(base)


def near_gap(tic, t_ev, dur_h, gap_h=1.0, margin_d=0.3):
    try:
        z = np.load(res_dir / "binned" / f"{tic}.npz")
    except FileNotFoundError:
        return True
    t = z["t"]
    dt = np.diff(t)
    gi = np.where(dt > gap_h / 24)[0]
    edges = np.concatenate([t[gi], t[gi + 1], t[:1], t[-1:]])
    return bool(np.min(np.abs(edges - t_ev)) < margin_d + dur_h / 48)


def dump(name, lst, key):
    lst.sort(key=key, reverse=True)
    if not lst:
        print(name, 0)
        return
    with open(out / f"{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(lst[0].keys()))
        w.writeheader()
        w.writerows(lst)
    print(name, len(lst))


dump("single", single, lambda d: d["snr_red"])
dump("multi", multi, lambda d: d["n"])
dump("periodic_untce", periodic, lambda d: d["bls_sde"] or 0)

new_single = [s for s in single if not s["toi"] and not s["in_tce"] and s["ratio"] > 1.6]
for s_ in new_single:
    s_["near_gap"] = near_gap(s_["tic"], s_["t"], s_["dur_h"])
# simultaneous events in nearby stars -> blend groups
from astropy.coordinates import SkyCoord
import astropy.units as u
allev = [(r["tic"], r["ra"], r["dec"], e["t"]) for r in ok for e in r["events"] if e["snr_red"] > 6]
if allev:
    ev_t = np.array([a[3] for a in allev]); ev_c = SkyCoord([a[1] for a in allev], [a[2] for a in allev], unit="deg")
for s_ in new_single:
    c0 = SkyCoord(s_["ra"], s_["dec"], unit="deg")
    m = (np.abs(ev_t - s_["t"]) < 0.08) & (ev_c.separation(c0).arcsec < 300)
    s_["blend_with"] = ";".join(str(allev[i][0]) for i in np.where(m)[0] if allev[i][0] != s_["tic"])
new_single = [s_ for s_ in new_single if not s_["near_gap"]]
print("single-event, not TOI/TCE, unique (ratio>1.6):", len(new_single))
dump("single_new", new_single, lambda d: d["snr_red"])


def plot(tic, t_ev, dur_h, title, path):
    z = np.load(res_dir / "binned" / f"{tic}.npz")
    t, f, tr = z["t"], z["f"], z["trend"]
    r = f / tr - 1
    fig, ax = plt.subplots(3, 1, figsize=(11, 8))
    ax[0].plot(t, f, ".", ms=1.5, color="k"); ax[0].plot(t, tr, "-", color="tab:orange", lw=0.8)
    ax[0].axvline(t_ev, color="r", alpha=0.3); ax[0].set_title(title, fontsize=9)
    ax[1].plot(t, r * 1e3, ".", ms=1.5, color="k"); ax[1].axvline(t_ev, color="r", alpha=0.3)
    ax[1].set_ylabel("resid [ppt]")
    w = np.abs(t - t_ev) < max(1.0, 3 * dur_h / 24)
    ax[2].plot((t[w] - t_ev) * 24, r[w] * 1e3, ".", ms=3, color="k")
    ax2 = ax[2].twinx(); ax2.plot((t[w] - t_ev) * 24, z["bkg"][w], "-", color="tab:blue", lw=0.6, alpha=0.6)
    ax2.set_ylabel("bkg", color="tab:blue")
    ax[2].set_xlabel("hours from event"); ax[2].set_ylabel("resid [ppt]")
    fig.tight_layout(); fig.savefig(path, dpi=80); plt.close(fig)


pd = out / "plots"; pd.mkdir(exist_ok=True)
for s in new_single[:40]:
    plot(s["tic"], s["t"], s["dur_h"],
         f'TIC {s["tic"]} T={s["tmag"]:.1f} Teff={s["teff"]} R={s["rad"]} | t={s["t"]:.3f} '
         f'dur={s["dur_h"]}h depth={s["depth_ppm"]}ppm SNR={s["snr_red"]} ratio={s["ratio"]} crowd={s["crowd"]:.2f}',
         pd / f'single_{s["tic"]}.png')
print("plots written")
