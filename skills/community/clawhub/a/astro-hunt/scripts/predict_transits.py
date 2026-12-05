"""Predict future transits (UTC, with the barycentric correction) and ground observability.

Usage:
  python -I predict_transits.py --ra 39.30722 --dec -26.31462 --period 36.878316 --period-err 0.000102 \
      --t0 2461315.49149 --t0-err 0.00248 --t14 5.96 [--ttv-rms-min 0] [--n 6] [--start 2026-12-01] \
      [--sites "SAAO:20.81:-32.38:1798,Teide:-16.51:28.30:2390"] [--out prefix]

T0 is BJD_TDB of a mid-transit (BTJD + 2457000). Each epoch's 1-sigma is
sqrt(sigma_T0^2 + (n*sigma_P)^2 + ttv_rms^2). The printed window is at least +/-2 sigma.
Use --ttv-rms-min when the transits show TTVs: a linear ephemeris then underestimates the error.
Observable means target altitude > --min-alt (default 25 deg) with the Sun below -12 deg.
Writes <prefix>_predictions.csv and <prefix>_visibility.txt when --out is given.

Pitfall this script exists for: converting BJD_TDB to UTC without removing the barycentric
light-travel time (up to +/-8.3 min) put one of our published predictions 4 min off.
"""
import argparse
import csv

import numpy as np
import astropy.units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_sun
from astropy.time import Time

DEFAULT_SITES = ("SAAO Sutherland:20.81:-32.38:1798,Siding Spring:149.07:-31.27:1165,"
                 "La Silla:-70.73:-29.26:2400,Cerro Tololo:-70.81:-30.17:2207,Teide:-16.51:28.30:2390,"
                 "Calar Alto:-2.55:37.22:2168,Mt Abu:72.78:24.65:1680,Hanle:78.96:32.78:4500,"
                 "Kitt Peak:-111.60:31.96:2096,Mauna Kea:-155.47:19.82:4205")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ra", type=float, required=True); ap.add_argument("--dec", type=float, required=True)
    ap.add_argument("--period", type=float, required=True); ap.add_argument("--period-err", type=float, default=0.0)
    ap.add_argument("--t0", type=float, required=True, help="mid-transit BJD_TDB")
    ap.add_argument("--t0-err", type=float, default=0.0); ap.add_argument("--t14", type=float, required=True, help="hours")
    ap.add_argument("--ttv-rms-min", type=float, default=0.0); ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--start", default=None, help="UTC date; default now"); ap.add_argument("--min-alt", type=float, default=25)
    ap.add_argument("--sites", default=DEFAULT_SITES); ap.add_argument("--out", default=None)
    a = ap.parse_args()

    star = SkyCoord(a.ra * u.deg, a.dec * u.deg)
    geo = EarthLocation.from_geocentric(0, 0, 0, unit=u.m)
    start = Time(a.start) if a.start else Time.now()
    # first epoch after start (approximate in BJD is fine for the count)
    n0 = int(np.ceil((start.tdb.jd - a.t0) / a.period))
    sites = []
    for s in a.sites.split(","):
        name, lon, lat, h = s.rsplit(":", 3)
        sites.append((name, EarthLocation(lon=float(lon) * u.deg, lat=float(lat) * u.deg, height=float(h) * u.m)))
    rows, vis = [], []
    for n in range(n0, n0 + a.n):
        bjd = a.t0 + n * a.period
        sig = np.sqrt(a.t0_err ** 2 + (n * a.period_err) ** 2 + (a.ttv_rms_min / 1440) ** 2)
        win = max(2 * sig, 2 * a.ttv_rms_min / 1440)
        t = Time(bjd, format="jd", scale="tdb", location=geo)
        tg = (t - t.light_travel_time(star, kind="barycentric")).utc
        ing, egr = tg - a.t14 / 2 * u.hour, tg + a.t14 / 2 * u.hour
        rows.append(dict(epoch=n, mid_BJD_TDB=f"{bjd:.5f}", mid_UTC=tg.strftime("%Y-%m-%d %H:%M"),
                         ingress_UTC=ing.strftime("%Y-%m-%d %H:%M"), egress_UTC=egr.strftime("%Y-%m-%d %H:%M"),
                         sigma_min=f"{sig * 1440:.1f}", window_pm_min=f"{win * 1440:.0f}"))
        grid = (ing - win * u.day) + np.linspace(0, a.t14 / 24 + 2 * win, 400) * u.day
        sun = get_sun(grid); core = (grid >= ing) & (grid <= egr)
        lines = [f"Epoch {n}: mid {tg.strftime('%Y-%m-%d %H:%M')} UTC (ingress {ing.strftime('%H:%M')}, "
                 f"egress {egr.strftime('%H:%M')}, 1-sigma {sig * 1440:.1f} min)"]
        for name, loc in sites:
            fr = AltAz(obstime=grid, location=loc)
            alt = star.transform_to(fr).alt.deg; salt = sun.transform_to(fr).alt.deg
            ok = (alt > a.min_alt) & (salt < -12)
            frac = ok[core].mean() if core.any() else 0
            span = f"{grid[ok][0].strftime('%H:%M')}-{grid[ok][-1].strftime('%H:%M')} UTC" if ok.any() else "-"
            parts = [p for p, m in (("ingress", ok[core][:5].any()), ("mid", ok[core][len(ok[core]) // 2]),
                                    ("egress", ok[core][-5:].any())) if m] if core.any() else []
            lines.append(f"  {name:18s} {frac * 100:4.0f}% of T14  {span:20s} max alt {alt.max():3.0f}  {'+'.join(parts)}")
        vis.append("\n".join(lines))
    print("\n\n".join(vis))
    if a.out:
        with open(a.out + "_predictions.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        with open(a.out + "_visibility.txt", "w") as fh:
            fh.write(f"P = {a.period} +/- {a.period_err} d; T0 = {a.t0} +/- {a.t0_err} BJD_TDB; T14 = {a.t14} h; "
                     f"TTV rms = {a.ttv_rms_min} min; alt > {a.min_alt} deg, Sun < -12 deg\n\n" + "\n\n".join(vis) + "\n")


if __name__ == "__main__":
    main()
