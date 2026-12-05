"""Streaming hunt over the QLP (FFI) light curves of one sector: single events (hunt.py) + anomalies (rarezas.py).

Downloads each light curve to a temp dir, analyses it and deletes it, so a 400k-star sector needs
<1 GB of output. Resumable (skips TICs already in results.jsonl).

Usage: python -I qlp_hunt.py <target_list.csv> <sNNNN> <out_dir> [workers] [limit]
  target_list.csv: one row per target with a TIC column (QLP target list for the sector).
Env: QLP_DL (download threads, default 12), QLP_TMP (temp dir, default <out>/tmp),
     QLP_MIN_FREE_GB (stop keeping npz below this free space, default 8), QLP_KEEP=0 (never keep npz).
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
import traceback
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, ThreadPoolExecutor, wait
from pathlib import Path

import numpy as np
from astropy.io import fits

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hunt as H  # noqa: E402
import rarezas as R  # noqa: E402

BIN_D = H.BIN_D


def qlp_url(tic: int, sector: str) -> str:
    s16 = f"{tic:016d}"
    parts = "/".join(s16[i:i + 4] for i in range(0, 16, 4))
    return (f"https://archive.stsci.edu/hlsps/qlp/{sector}/{parts}/"
            f"hlsp_qlp_tess_ffi_{sector}-{s16}_tess_v01_llc.fits")


def bin_series(t, cols, t0, nmin=2):
    idx = np.floor((t - t0) / BIN_D).astype(np.int64)
    n = np.bincount(idx)
    keep = n >= nmin
    out = [np.bincount(idx, weights=t)[keep] / n[keep]]
    for c in cols:
        out.append(np.bincount(idx, weights=c)[keep] / n[keep])
    return out, n[keep]


def coarse_bls(t, r):
    """Coarse BLS (0.3-14 d) only to flag binaries/periodic signals; the QLP TOI search already covers the fine periodic search."""
    from astropy.timeseries import BoxLeastSquares
    ok = np.isfinite(r)
    if ok.sum() < 200:
        return {}
    b = BoxLeastSquares(t[ok], r[ok])
    periods = np.exp(np.linspace(np.log(0.3), np.log(14.0), 2500))
    res = b.power(periods, np.array([0.04, 0.1, 0.2]), objective="snr")
    p = np.nan_to_num(np.asarray(res.power))
    i = int(np.argmax(p))
    return dict(bls_P=float(res.period[i]), bls_t0=float(res.transit_time[i]), bls_dur=float(res.duration[i]),
                bls_depth=float(res.depth[i]), bls_snr=float(p[i]), bls_sde=float((p[i] - p.mean()) / (p.std() + 1e-12)))


def clean_ev(ev, sysmax=4.0, edge=0.3):
    if ev.get("edge_d", 9) < edge or ev.get("gap"):
        return False
    return all(not (np.isfinite(ev.get(k, 0) or 0) and abs(ev.get(k, 0) or 0) > sysmax)
               for k in ("bkg_sig", "c1_sig", "c2_sig"))


def analyze(path: Path, sector: str, keep_dir: Path, save_ok: bool) -> dict:
    with fits.open(path, memmap=False) as h:
        h0 = h[0].header
        d = h[1].data
        names = d.columns.names
        t = np.array(d["TIME"], float)
        fcol = "SYS_RM_FLUX" if "SYS_RM_FLUX" in names else "SAP_FLUX"
        f = np.array(d[fcol], float)
        if np.isfinite(f).mean() < 0.5 and fcol != "SAP_FLUX":
            fcol, f = "SAP_FLUX", np.array(d["SAP_FLUX"], float)
        q = np.array(d["QUALITY"])
        bkg = np.array(d["SAP_BKG"], float)
        c1 = np.array(d["SAP_X"], float)
        c2 = np.array(d["SAP_Y"], float)
    tic = int(path.name.split("-")[1][:16])
    meta = dict(tic=tic, sector=sector, tmag=h0.get("TESSMAG"), teff=h0.get("TEFF"), rad=h0.get("RADIUS"),
                logg=h0.get("LOGG"), ra=h0.get("RA_OBJ"), dec=h0.get("DEC_OBJ"), cam=h0.get("CAMERA"),
                ccd=h0.get("CCD"), fcol=fcol)
    m = np.isfinite(t) & np.isfinite(f) & (q == 0) & np.isfinite(bkg) & np.isfinite(c1) & np.isfinite(c2) & (f > 0)
    if m.sum() < 1000:
        meta["status"] = "few_points"
        return meta
    t, f, bkg, c1, c2 = t[m], f[m], bkg[m], c1[m], c2[m]
    f = f / np.median(f)
    (tb, fb, bb, c1b, c2b), nb = bin_series(t, [f, bkg, c1, c2], t[0])
    if tb.size < 500:
        meta["status"] = "few_points"
        return meta
    trend, seg_id = H.detrend(tb, fb)
    r = fb / trend - 1
    sig_bin = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))
    meta["sig_bin"] = float(sig_bin)
    rr = r[np.isfinite(r)]
    meta["n_low5"] = int(np.sum(rr < -5 * sig_bin))
    meta["n_high5"] = int(np.sum(rr > 5 * sig_bin))
    meta["skew"] = float(np.mean(((rr - rr.mean()) / (rr.std() + 1e-12)) ** 3))
    evs = H.box_search(tb, r, seg_id, sig_bin)
    for ev in evs:
        ev.update(H.event_diag(ev, tb, r, bb, c1b, c2b, seg_id))
    meta["events"] = [ev for ev in evs if ev.get("snr_red", 0) >= 5]
    meta.update(coarse_bls(tb, r))
    # anomaly lane on the same binned series
    sdir = keep_dir.parent / "_work"
    sdir.mkdir(exist_ok=True)
    npz = sdir / f"{tic}.npz"
    np.savez_compressed(npz, t=tb.astype(np.float64), f=fb.astype(np.float32), trend=trend.astype(np.float32),
                        bkg=bb.astype(np.float32), c1=c1b.astype(np.float32), c2=c2b.astype(np.float32))
    rz = R.analyze(str(npz)) or {}
    meta["rz_events"] = [e for e in rz.get("events", []) if e.get("snr", 0) >= 6]
    meta["rz_long"] = rz.get("long", [])
    meta["rz_bumps"] = rz.get("bumps", [])
    # keep binned npz only for strong events (everything else can be re-downloaded from MAST)
    interesting = (
        any(e.get("snr_red", 0) >= 9 and e.get("depth", 0) > 4 * sig_bin and clean_ev(e, 3.0) for e in meta["events"])
        or any(clean_ev(e, 3.0) and e.get("snr", 0) >= 15 for e in meta["rz_events"])
        or any(clean_ev(e, 3.0) and e.get("depth", 0) > 6 * sig_bin and e.get("edge_d", 0) > 0.8 for e in meta["rz_long"])
    )
    meta["kept"] = bool(interesting and save_ok and os.environ.get("QLP_KEEP", "0") == "1")
    # trim output: ~400k stars per sector
    meta["events"] = [e for e in meta["events"] if e.get("snr_red", 0) >= 6]
    seen, rze = set(), []
    for e in sorted(meta["rz_events"], key=lambda e: -e.get("snr", 0)):
        k = round(e["t"], 2)
        if k not in seen and e.get("snr", 0) >= 8:
            seen.add(k)
            rze.append(e)
    meta["rz_events"] = rze[:6]
    meta["rz_bumps"] = sorted(meta["rz_bumps"], key=lambda e: -e.get("amp", 0))[:4]
    if meta["kept"]:
        shutil.move(str(npz), keep_dir / npz.name)
    else:
        npz.unlink(missing_ok=True)
    meta["status"] = "ok"
    return meta


def download(url: str, dest: Path, tries: int = 6) -> None:
    last = None
    for k in range(tries):
        try:
            with H._session().get(url, timeout=120, stream=True) as r:
                if r.status_code == 404:
                    raise FileNotFoundError("404")
                r.raise_for_status()
                with open(dest, "wb") as fh:
                    for chunk in r.iter_content(1 << 16):
                        fh.write(chunk)
            if dest.stat().st_size > 50_000:
                return
            last = f"short file {dest.stat().st_size}"
        except FileNotFoundError:
            raise
        except Exception as e:  # noqa: BLE001
            last = repr(e)[:200]
        time.sleep(min(60, 4 * 2 ** k))
    raise RuntimeError(f"download failed: {last}")


def rnd(o):
    if isinstance(o, float):
        return float(f"{o:.6g}") if np.isfinite(o) else None
    if isinstance(o, dict):
        return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list):
        return [rnd(v) for v in o]
    return o


def fetch(url: str, tmp_dir: str):
    p = Path(tmp_dir) / url.split("/")[-1]
    try:
        download(url, p)
        return url, str(p), None
    except Exception as e:  # noqa: BLE001
        return url, str(p), repr(e)[:300]


def worker(url, path, sector, keep_dir, save_ok):
    p = Path(path)
    try:
        return analyze(p, sector, Path(keep_dir), save_ok)
    except Exception as e:  # noqa: BLE001
        return dict(url=url, status="error", err=repr(e)[:300], tb=traceback.format_exc()[-600:])
    finally:
        p.unlink(missing_ok=True)


def main():
    tl, sector, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    limit = int(sys.argv[5]) if len(sys.argv) > 5 else None
    tics = [int(line.split(",")[0]) for line in tl.read_text().splitlines() if line and not line.startswith("#")]
    if limit:
        tics = tics[:limit]
    out.mkdir(parents=True, exist_ok=True)
    keep = out / "binned"
    keep.mkdir(exist_ok=True)
    tmp = Path(os.environ.get("QLP_TMP", out / "tmp"))
    tmp.mkdir(parents=True, exist_ok=True)
    res_path = out / "results.jsonl"
    done = set()
    if res_path.exists():
        for line in res_path.read_text().splitlines():
            try:
                j = json.loads(line)
                if j.get("status") in ("ok", "few_points"):
                    done.add(j["tic"])
            except Exception:  # noqa: BLE001
                pass
    todo = [qlp_url(t, sector) for t in tics if t not in done]
    print(f"{len(tics)} targets, {len(todo)} to do", flush=True)
    min_free = float(os.environ.get("QLP_MIN_FREE_GB", "8"))
    dl_workers = int(os.environ.get("QLP_DL", "12"))
    t0 = time.time()
    k = 0
    with ProcessPoolExecutor(workers) as ex, ThreadPoolExecutor(dl_workers) as dl, open(res_path, "a") as fh:
        it = iter(todo)
        dl_f, an_f = set(), set()

        def top_up():
            while len(dl_f) + len(an_f) < 3 * workers:
                u = next(it, None)
                if u is None:
                    return
                dl_f.add(dl.submit(fetch, u, str(tmp)))

        top_up()
        save_ok = True
        while dl_f or an_f:
            done_set, _ = wait(dl_f | an_f, return_when=FIRST_COMPLETED)
            for fu in done_set:
                if fu in dl_f:
                    dl_f.discard(fu)
                    url, path, err = fu.result()
                    if err:
                        fh.write(json.dumps(dict(url=url, status="error", err=err)) + "\n")
                        k += 1
                    else:
                        an_f.add(ex.submit(worker, url, path, sector, str(keep), save_ok))
                else:
                    an_f.discard(fu)
                    fh.write(json.dumps(rnd(fu.result()), separators=(",", ":")) + "\n")
                    k += 1
                    if k % 500 == 0:
                        fh.flush()
                        free = shutil.disk_usage(out).free / 1e9
                        save_ok = free > min_free
                        el = time.time() - t0
                        print(f"{k}/{len(todo)} {k / el:.2f}/s eta {(len(todo) - k) / max(k / el, 1e-9) / 3600:.1f} h"
                              f" free {free:.1f} GB", flush=True)
            top_up()
    print("done", flush=True)


if __name__ == "__main__":
    main()
