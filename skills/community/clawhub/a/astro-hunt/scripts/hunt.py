"""TESS single-event / dipper hunter.

Downloads SPOC 2-min light curves for one sector, detrends them, searches for
non-periodic box-shaped dips (single transits, dipper events) plus a coarse BLS,
records diagnostics (background, centroid shift), keeps 10-min binned light
curves and deletes the raw FITS.

Usage: python -I hunt.py <curl_script> <out_dir> [workers] [limit]
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares

BIN_D = 10.0 / 1440.0          # 10 min bins
GAP_D = 0.5                    # segment split
TREND_W = 1.5                  # days, sliding median window
DURS_H = [1, 2, 3, 4, 6, 8, 12]
MAX_EVENTS = 5


def static_url(url: str) -> str:
    name = url.split("/")[-1].split("uri=")[-1].split("/")[-1]
    tic16 = re.search(r"-(\d{16})-", name).group(1)
    sec = re.search(r"-(s\d{4})-", name).group(1)
    parts = "/".join(tic16[i:i + 4] for i in range(0, 16, 4))
    return f"https://archive.stsci.edu/missions/tess/tid/{sec}/{parts}/{name}"


_SESSION = None


def _session():
    global _SESSION
    if _SESSION is None:
        _SESSION = requests.Session()
    return _SESSION


def download(url: str, dest: Path, tries: int = 8) -> None:
    last = None
    for k in range(tries):
        u = static_url(url) if k % 2 == 0 else url
        try:
            with _session().get(u, timeout=120, stream=True) as r:
                r.raise_for_status()
                with open(dest, "wb") as fh:
                    for chunk in r.iter_content(1 << 16):
                        fh.write(chunk)
            if dest.stat().st_size > 100_000:
                return
            last = f"short file {dest.stat().st_size}"
        except Exception as e:
            last = repr(e)[:200]
        time.sleep(min(60, 4 * 2 ** k))
    raise RuntimeError(f"download failed: {last}")


def bin_series(t, cols, t0):
    idx = np.floor((t - t0) / BIN_D).astype(np.int64)
    n = np.bincount(idx)
    keep = n >= 3
    out = [((np.bincount(idx, weights=t)[keep]) / n[keep])]
    for c in cols:
        out.append(np.bincount(idx, weights=c)[keep] / n[keep])
    return out, n[keep]


def sliding_median(t, y, mask, w):
    tr = np.full_like(y, np.nan)
    tt, yy = t[mask], y[mask]
    lo = np.searchsorted(tt, t - w / 2)
    hi = np.searchsorted(tt, t + w / 2)
    for i in range(len(t)):
        if hi[i] - lo[i] >= 10:
            tr[i] = np.median(yy[lo[i]:hi[i]])
    return tr


def detrend(t, f):
    seg_id = np.concatenate([[0], np.cumsum(np.diff(t) > GAP_D)])
    trend = np.full_like(f, np.nan)
    good = np.ones_like(f, bool)
    for _ in range(3):
        for s in np.unique(seg_id):
            m = seg_id == s
            trend[m] = sliding_median(t[m], f[m], good[m], TREND_W)
        r = f / trend - 1
        sig = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))
        good = np.isfinite(r) & (np.abs(r) < 3 * sig)
    return trend, seg_id


def box_search(t, r, seg_id, sigma_w):
    """Gap-aware box filter on a uniform grid per segment."""
    events = []
    grid_res = []
    for s in np.unique(seg_id):
        m = np.where(seg_id == s)[0]
        if len(m) < 20:
            continue
        ts = t[m]
        gi = np.round((ts - ts[0]) / BIN_D).astype(int)
        L = gi[-1] + 1
        val = np.zeros(L)
        cnt = np.zeros(L)
        val[gi] = np.nan_to_num(r[m])
        cnt[gi] = np.isfinite(r[m])
        cs = np.concatenate([[0], np.cumsum(val)])
        cc = np.concatenate([[0], np.cumsum(cnt)])
        tg = ts[0] + np.arange(L) * BIN_D
        edge_dist = np.minimum(tg - ts[0], ts[-1] - tg)
        grid_res.append((tg, cs, cc, L, edge_dist))
    per_dur = {}
    for dh in DURS_H:
        D = int(round(dh * 60 / 10))
        all_mean, all_t, all_n, all_edge = [], [], [], []
        for tg, cs, cc, L, edge in grid_res:
            if L <= D:
                continue
            ssum = cs[D:] - cs[:-D]
            n = cc[D:] - cc[:-D]
            mid = tg[: L - D + 1] + (D - 1) * BIN_D / 2
            ok = n >= 0.7 * D
            all_mean.append(np.where(ok, ssum / np.maximum(n, 1), np.nan))
            all_t.append(mid)
            all_n.append(n)
            all_edge.append(edge[: L - D + 1] + 0)
        if not all_mean:
            continue
        bm = np.concatenate(all_mean)
        bt = np.concatenate(all_t)
        bn = np.concatenate(all_n)
        # red-noise sigma of box means at this duration
        fin = np.isfinite(bm)
        if fin.sum() < 50:
            continue
        sig_red = 1.4826 * np.median(np.abs(bm[fin] - np.median(bm[fin])))
        snr_red = -bm / max(sig_red, 1e-9)
        snr_w = -bm * np.sqrt(np.maximum(bn, 1)) / sigma_w
        per_dur[dh] = (bt, bm, snr_red, snr_w, sig_red)
    # greedy event extraction across durations
    taken = []
    for _ in range(MAX_EVENTS):
        best = None
        for dh, (bt, bm, sr, sw, sg) in per_dur.items():
            srm = sr.copy()
            for tc, half in taken:
                srm[np.abs(bt - tc) < half] = -np.inf
            srm[~np.isfinite(srm)] = -np.inf
            i = int(np.argmax(srm))
            if best is None or srm[i] > best[0]:
                best = (srm[i], dh, bt[i], -bm[i], sw[i], sg)
        if best is None or not np.isfinite(best[0]):
            break
        snr, dh, tc, depth, sw, sg = best
        events.append(dict(t=float(tc), dur_h=dh, depth=float(depth), snr_red=float(snr),
                           snr_white=float(sw), sig_red=float(sg)))
        taken.append((tc, max(dh / 24.0, 0.3)))
    return events


def event_diag(ev, t, r, bkg, c1, c2, seg_id):
    half = ev["dur_h"] / 48.0
    inn = np.abs(t - ev["t"]) < half
    near = (np.abs(t - ev["t"]) > 2 * half) & (np.abs(t - ev["t"]) < 2 * half + 1.0)
    d = {}
    if inn.sum() < 3 or near.sum() < 10:
        return d
    for name, arr in (("bkg", bkg), ("c1", c1), ("c2", c2)):
        a_in = np.nanmean(arr[inn])
        a_out = np.nanmedian(arr[near])
        s_out = 1.4826 * np.nanmedian(np.abs(arr[near] - a_out)) / np.sqrt(max(inn.sum(), 1))
        d[name + "_shift"] = float(a_in - a_out)
        d[name + "_sig"] = float((a_in - a_out) / s_out) if s_out > 0 else float("nan")
    # distance of event to nearest segment edge / gap
    seg = seg_id[np.argmin(np.abs(t - ev["t"]))]
    ts = t[seg_id == seg]
    d["edge_d"] = float(min(ev["t"] - ts[0], ts[-1] - ev["t"]))
    # shape: fraction of in-event bins below -2 sigma
    sig = ev["sig_red"] * np.sqrt(ev["dur_h"] * 6)
    d["frac_low"] = float(np.mean(r[inn] < -ev["depth"] / 2))
    return d


def run_bls(t, r):
    ok = np.isfinite(r)
    if ok.sum() < 200:
        return {}
    bls = BoxLeastSquares(t[ok], r[ok])
    periods = np.exp(np.linspace(np.log(0.5), np.log(14.0), 12000))
    durs = np.array([0.04, 0.08, 0.12, 0.17, 0.25])
    res = bls.power(periods, durs, objective="snr")
    p = np.asarray(res.power)
    i = int(np.argmax(p))
    sde = (p[i] - np.mean(p)) / np.std(p)
    return dict(bls_P=float(res.period[i]), bls_t0=float(res.transit_time[i]),
                bls_dur=float(res.duration[i]), bls_depth=float(res.depth[i]),
                bls_snr=float(p[i]), bls_sde=float(sde))


def analyze(path: Path, binned_dir: Path) -> dict:
    with fits.open(path, memmap=False) as h:
        h0, h1 = h[0].header, h[1].header
        d = h[1].data
        t = np.array(d["TIME"], float)
        f = np.array(d["PDCSAP_FLUX"], float)
        q = np.array(d["QUALITY"])
        bkg = np.array(d["SAP_BKG"], float)
        c1 = np.array(d["MOM_CENTR1"], float)
        c2 = np.array(d["MOM_CENTR2"], float)
    meta = dict(tic=int(h0["TICID"]), tmag=h0.get("TESSMAG"), teff=h0.get("TEFF"),
                rad=h0.get("RADIUS"), ra=h0.get("RA_OBJ"), dec=h0.get("DEC_OBJ"),
                cam=h0.get("CAMERA"), ccd=h0.get("CCD"), crowd=h1.get("CROWDSAP"),
                cdpp1=h1.get("CDPP1_0"))
    m = np.isfinite(t) & np.isfinite(f) & (q == 0) & np.isfinite(bkg) & np.isfinite(c1) & np.isfinite(c2)
    if m.sum() < 2000:
        meta["status"] = "few_points"
        return meta
    t, f, bkg, c1, c2 = t[m], f[m], bkg[m], c1[m], c2[m]
    f = f / np.median(f)
    (tb, fb, bb, c1b, c2b), nb = bin_series(t, [f, bkg, c1, c2], t[0])
    trend, seg_id = detrend(tb, fb)
    r = fb / trend - 1
    sig_w = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r))) * np.sqrt(nb.mean())  # per-2min
    sig_bin = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))
    meta["sig_bin"] = float(sig_bin)
    fin = np.isfinite(r)
    rr = r[fin]
    meta["n_low5"] = int(np.sum(rr < -5 * sig_bin))
    meta["n_high5"] = int(np.sum(rr > 5 * sig_bin))
    meta["skew"] = float(np.mean(((rr - rr.mean()) / rr.std()) ** 3))
    evs = box_search(tb, r, seg_id, sig_bin)
    for ev in evs:
        ev.update(event_diag(ev, tb, r, bb, c1b, c2b, seg_id))
    meta["events"] = evs
    meta.update(run_bls(tb, r))
    np.savez_compressed(binned_dir / f"{meta['tic']}.npz", t=tb.astype(np.float64),
                        f=fb.astype(np.float32), trend=trend.astype(np.float32),
                        bkg=bb.astype(np.float32), c1=c1b.astype(np.float32),
                        c2=c2b.astype(np.float32))
    meta["status"] = "ok"
    return meta


def fetch(url: str, tmp_dir: str):
    p = Path(tmp_dir) / url.split("/")[-1]
    try:
        download(url, p)
        return url, str(p), None
    except Exception as e:
        return url, str(p), repr(e)[:300]


def worker(url: str, path: str, binned_dir: str) -> dict:
    p = Path(path)
    try:
        return analyze(p, Path(binned_dir))
    except Exception as e:
        return dict(url=url, status="error", err=repr(e)[:300], tb=traceback.format_exc()[-600:])
    finally:
        try:
            p.unlink()
        except FileNotFoundError:
            pass


def main():
    script, out = Path(sys.argv[1]), Path(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else None
    urls = re.findall(r"(https://\S+_lc\.fits)", script.read_text())
    if limit:
        urls = urls[:limit]
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "tmp"; tmp.mkdir(exist_ok=True)
    binned = out / "binned"; binned.mkdir(exist_ok=True)
    res_path = out / "results.jsonl"
    done = set()
    if res_path.exists():
        for line in res_path.read_text().splitlines():
            try:
                j = json.loads(line)
                if j.get("status") in ("ok", "few_points"):
                    done.add(j.get("tic"))
            except Exception:
                pass
    todo = []
    for u in urls:
        tic = int(re.search(r"-(\d{16})-", u).group(1))
        if tic in done or u in done:
            continue
        todo.append(u)
    print(f"{len(urls)} urls, {len(todo)} to do", flush=True)
    t0 = time.time()
    from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
    dl_workers = int(os.environ.get("HUNT_DL", "3"))
    k = 0
    with ProcessPoolExecutor(workers) as ex, ThreadPoolExecutor(dl_workers) as dl, open(res_path, "a") as fh:
        it = iter(todo)
        dl_futs = set()
        an_futs = set()
        def top_up():
            while len(dl_futs) + len(an_futs) < 3 * workers:
                u = next(it, None)
                if u is None:
                    return
                dl_futs.add(dl.submit(fetch, u, str(tmp)))
        top_up()
        while dl_futs or an_futs:
            done_set, _ = wait(dl_futs | an_futs, return_when=FIRST_COMPLETED)
            for fu in done_set:
                if fu in dl_futs:
                    dl_futs.discard(fu)
                    url, path, err = fu.result()
                    if err:
                        fh.write(json.dumps(dict(url=url, status="error", err=err)) + "\n"); fh.flush()
                        k += 1
                    else:
                        an_futs.add(ex.submit(worker, url, path, str(binned)))
                else:
                    an_futs.discard(fu)
                    fh.write(json.dumps(fu.result(), default=float) + "\n"); fh.flush()
                    k += 1
                    if k % 200 == 0:
                        el = time.time() - t0
                        print(f"{k}/{len(todo)} {el/60:.1f} min, eta {(len(todo)-k)*el/k/60:.1f} min", flush=True)
            top_up()
    print("done", flush=True)


if __name__ == "__main__":
    main()
