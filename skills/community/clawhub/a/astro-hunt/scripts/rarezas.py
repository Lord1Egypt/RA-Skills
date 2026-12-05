"""Anomaly lane: light curves that a transit filter throws away.

Categories:
  asym    - deep asymmetric dips (very different ingress/egress: dust tails, exocomets)
  cluster - several non-periodic dips of different depth/duration (Boyajian-like / dippers)
  long    - long dips (>0.8 d) without background/centroid signature (disks, occultations)
  bump    - symmetric brightenings lasting hours (not flares: lensing, echoes)

Usage: python -I rarezas.py s106 s107 s108
  reads  $ASTRO_HUNT_HOME/results/<sector>/{results.jsonl,binned/*.npz} (hunt.py output)
  writes $ASTRO_HUNT_HOME/results/rarezas/{all.jsonl,top_*.jsonl}
Also imported by qlp_hunt.py (analyze()).
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("ASTRO_HUNT_HOME", ".")).resolve()  # workspace with data/ results/ reports/
RES = ROOT / "results"
OUT = RES / "rarezas"
BIN_D = 10.0 / 1440.0


def mad(x):
    x = x[np.isfinite(x)]
    if x.size < 20:
        return np.nan
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def smooth(y, n):
    if n <= 1:
        return y.copy()
    k = np.ones(n)
    ok = np.isfinite(y)
    num = np.convolve(np.where(ok, y, 0.0), k, "same")
    den = np.convolve(ok.astype(float), k, "same")
    with np.errstate(invalid="ignore", divide="ignore"):
        out = num / den
    out[den < n / 2] = np.nan
    return out


def segments(t, gap=0.5):
    cut = np.where(np.diff(t) > gap)[0] + 1
    return np.split(np.arange(t.size), cut)


def runs(mask):
    """indices (start, end_inclusive) of contiguous True runs"""
    m = np.concatenate([[False], mask, [False]])
    d = np.diff(m.astype(int))
    s = np.where(d == 1)[0]
    e = np.where(d == -1)[0] - 1
    return list(zip(s, e))


def aux_shift(arr, i0, i1, pad):
    lo = max(0, i0 - pad)
    hi = min(arr.size, i1 + 1 + pad)
    out = np.r_[arr[lo:i0], arr[i1 + 1:hi]]
    inn = arr[i0:i1 + 1]
    if out.size < 6 or inn.size < 2:
        return np.nan
    s = mad(out)
    if not np.isfinite(s) or s == 0:
        return np.nan
    return float((np.nanmean(inn) - np.nanmedian(out)) / (s / np.sqrt(inn.size)))


def analyze(path: str):
    try:
        d = np.load(path)
        t = d["t"]; f = d["f"].astype(float); tr = d["trend"].astype(float)
        bkg = d["bkg"].astype(float); c1 = d["c1"].astype(float); c2 = d["c2"].astype(float)
    except Exception as e:  # noqa: BLE001
        return None
    if t.size < 500:
        return None
    tic = int(Path(path).stem)
    sector = Path(path).parent.parent.name
    med = np.nanmedian(f)
    if not np.isfinite(med) or med <= 0:
        return None
    raw = f / med - 1.0
    with np.errstate(invalid="ignore", divide="ignore"):
        r = f / tr - 1.0
    sig = mad(r)
    if not np.isfinite(sig) or sig <= 0:
        return None
    out = {"tic": tic, "sector": sector, "sig": float(sig), "n": int(t.size)}
    events = []

    # --- dips in the detrended series (1 h scale) ---
    s1 = smooth(r, 6)
    sig1 = mad(s1)
    low = s1 < -5 * sig1
    for a, b in runs(np.nan_to_num(low, nan=False)):
        # expand to -1.5 sigma envelope
        while a > 0 and s1[a - 1] < -1.5 * sig1:
            a -= 1
        while b < s1.size - 1 and s1[b + 1] < -1.5 * sig1:
            b += 1
        if b - a < 3:
            continue
        seg = s1[a:b + 1]
        if np.isfinite(seg).sum() < 3:
            continue
        im = a + int(np.nanargmin(seg))
        depth = float(-s1[im])
        dur = float(t[b] - t[a])
        ing = float(t[im] - t[a]) + BIN_D
        egr = float(t[b] - t[im]) + BIN_D
        asym = float(np.log(egr / ing))
        # proximity to gaps / segment edges
        edge = min(t[a] - t[0], t[-1] - t[b])
        gapnear = bool(np.any(np.diff(t[max(0, a - 12):min(t.size, b + 13)]) > 0.1))
        pad = max(12, (b - a))
        events.append({
            "t": float(t[im]), "depth": depth, "dur_d": dur, "asym": asym,
            "snr": float(depth / sig1 * np.sqrt(max(b - a, 1) / 6)),
            "bkg_sig": aux_shift(bkg, a, b, pad), "c1_sig": aux_shift(c1, a, b, pad),
            "c2_sig": aux_shift(c2, a, b, pad), "edge_d": float(edge), "gap": gapnear,
        })
    out["events"] = events

    # --- long dips in the raw series (6 h scale), only inside segments ---
    longs = []
    s6 = smooth(raw, 36)
    sig6 = mad(s6 - smooth(s6, 432))  # 6-h scale noise against a 3-d trend
    for idx in segments(t):
        if idx.size < 300:
            continue
        ss = s6[idx]
        base = np.nanmedian(ss)
        lowm = (ss - base) < -5 * sig6
        for a, b in runs(np.nan_to_num(lowm, nan=False)):
            dur = float(t[idx[b]] - t[idx[a]])
            if dur < 0.8:
                continue
            A, B = idx[a], idx[b]
            longs.append({"t": float(t[(A + B) // 2]), "depth": float(base - np.nanmin(ss[a:b + 1])),
                          "dur_d": dur, "edge_d": float(min(t[A] - t[idx[0]], t[idx[-1]] - t[B])),
                          "bkg_sig": aux_shift(bkg, A, B, B - A), "c1_sig": aux_shift(c1, A, B, B - A),
                          "c2_sig": aux_shift(c2, A, B, B - A)})
    out["long"] = longs

    # --- symmetric brightenings ---
    bumps = []
    high = s1 > 6 * sig1
    for a, b in runs(np.nan_to_num(high, nan=False)):
        while a > 0 and s1[a - 1] > 1.5 * sig1:
            a -= 1
        while b < s1.size - 1 and s1[b + 1] > 1.5 * sig1:
            b += 1
        if b - a < 6:
            continue
        seg = s1[a:b + 1]
        im = a + int(np.nanargmax(seg))
        rise = float(t[im] - t[a]) + BIN_D
        fall = float(t[b] - t[im]) + BIN_D
        # raw peak in unsmoothed: flares have a single-bin spike
        peak_raw = float(np.nanmax(r[a:b + 1]))
        bumps.append({"t": float(t[im]), "amp": float(s1[im]), "dur_d": float(t[b] - t[a]),
                      "sym": float(np.log(fall / rise)), "spike": float(peak_raw / max(s1[im], 1e-9)),
                      "bkg_sig": aux_shift(bkg, a, b, max(12, b - a)),
                      "c1_sig": aux_shift(c1, a, b, max(12, b - a)),
                      "c2_sig": aux_shift(c2, a, b, max(12, b - a)),
                      "edge_d": float(min(t[a] - t[0], t[-1] - t[b]))})
    out["bumps"] = bumps
    return out


def clean(ev, edge=0.3, sysmax=4.0):
    if ev.get("edge_d", 9) < edge or ev.get("gap"):
        return False
    for k in ("bkg_sig", "c1_sig", "c2_sig"):
        v = ev.get(k)
        if v is not None and np.isfinite(v) and abs(v) > sysmax:
            return False
    return True


def periodic(times, tol=0.02):
    """True if event times are consistent with a single period (or its harmonics)."""
    ts = np.sort(np.asarray(times))
    if ts.size < 3:
        return False
    d = np.diff(ts)
    p = d.min()
    if p <= 0:
        return True
    k = d / p
    return bool(np.all(np.abs(k - np.round(k)) < tol * np.maximum(k, 1)))


def main(sectors):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for s in sectors:
        for line in open(RES / s / "results.jsonl"):
            try:
                m = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            meta[(s, m.get("tic"))] = {k: m.get(k) for k in ("tmag", "teff", "rad", "crowd", "ra", "dec")}
    files = [str(p) for s in sectors for p in (RES / s / "binned").glob("*.npz")]
    print(f"{len(files)} light curves", flush=True)
    rows = []
    with ProcessPoolExecutor(6) as ex:
        for i, res in enumerate(ex.map(analyze, files, chunksize=64)):
            if res:
                res.update(meta.get((res["sector"], res["tic"]), {}))
                rows.append(res)
            if i % 5000 == 0:
                print(i, flush=True)
    with open(OUT / "all.jsonl", "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")

    def okstar(r):
        c = r.get("crowd")
        tm = r.get("tmag")
        return (c is None or c >= 0.8) and (tm is None or tm >= 6.5)

    cats = {"asym": [], "cluster": [], "long": [], "bump": []}
    for r in rows:
        if not okstar(r):
            continue
        evs = [e for e in r["events"] if clean(e) and e["snr"] > 10]
        # asym: deep and strongly asymmetric, lasting hours
        for e in evs:
            if abs(e["asym"]) > 1.1 and e["dur_d"] > 0.15 and e["depth"] > 8 * r["sig"]:
                cats["asym"].append({"tic": r["tic"], "sector": r["sector"], "score": abs(e["asym"]) * e["snr"], **e,
                                     "tmag": r.get("tmag"), "teff": r.get("teff"), "rad": r.get("rad")})
        # cluster: >=3 clean non-periodic dips of unequal depth
        if len(evs) >= 3:
            dep = np.array([e["depth"] for e in evs])
            dur = np.array([e["dur_d"] for e in evs])
            cv = float(np.std(dep) / np.mean(dep))
            if not periodic([e["t"] for e in evs]) and (cv > 0.4 or np.std(dur) / np.mean(dur) > 0.5) \
                    and len(evs) <= 25:
                cats["cluster"].append({"tic": r["tic"], "sector": r["sector"], "score": cv * len(evs) * np.median([e["snr"] for e in evs]),
                                        "n": len(evs), "depth_cv": cv, "max_depth": float(dep.max()),
                                        "times": [round(e["t"], 3) for e in evs],
                                        "tmag": r.get("tmag"), "teff": r.get("teff"), "rad": r.get("rad")})
        for e in r["long"]:
            if clean(e, edge=0.5, sysmax=5.0):
                cats["long"].append({"tic": r["tic"], "sector": r["sector"], "score": e["depth"] / max(r["sig"], 1e-6) * e["dur_d"],
                                     **e, "tmag": r.get("tmag"), "teff": r.get("teff"), "rad": r.get("rad")})
        for e in r["bumps"]:
            if clean(e) and abs(e["sym"]) < 0.5 and e["dur_d"] > 0.12 and e["spike"] < 1.6:
                cats["bump"].append({"tic": r["tic"], "sector": r["sector"], "score": e["amp"] / r["sig"] * e["dur_d"],
                                     **e, "tmag": r.get("tmag"), "teff": r.get("teff"), "rad": r.get("rad")})
    summary = {}
    for k, v in cats.items():
        v.sort(key=lambda x: -x["score"])
        with open(OUT / f"top_{k}.jsonl", "w") as fh:
            for x in v:
                fh.write(json.dumps(x) + "\n")
        summary[k] = len(v)
    print(json.dumps(summary))


if __name__ == "__main__":
    main(sys.argv[1:] or ["s106", "s107", "s108"])
