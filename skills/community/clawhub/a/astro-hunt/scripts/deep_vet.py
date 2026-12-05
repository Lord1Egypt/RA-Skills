"""Deep vetting of single-event candidates.

Usage: python -I deep_vet.py <single_new.csv> <out.json> [max_n]
For each candidate: Gaia DR3 neighbourhood (contamination), target astrometry,
SIMBAD type, VSX match, other TESS 2-min sectors, implied planet radius and
circular-orbit period from duration.
"""
from __future__ import annotations

import csv
import json
import sys
import warnings

import numpy as np
import astropy.units as u
from astropy.coordinates import SkyCoord

warnings.filterwarnings("ignore")
from astroquery.simbad import Simbad
from astroquery.vizier import Vizier, conf as vconf
vconf.server = "vizier.cfa.harvard.edu"
from astroquery.simbad import conf as sconf
sconf.server = "simbad.harvard.edu"
from astroquery.mast import Observations

R_SUN_EARTH = 109.1


def gaia_neighbours(ra, dec, radius_arcsec=63):
    """Gaia DR3 via VizieR mirror (ESA archive may be down)."""
    v = Vizier(columns=["Source", "RA_ICRS", "DE_ICRS", "Gmag", "Plx", "RUWE", "NSS", "_r"],
               row_limit=500, vizier_server="vizier.cfa.harvard.edu")
    res = v.query_region(SkyCoord(ra, dec, unit="deg"), radius=radius_arcsec * u.arcsec,
                         catalog="I/355/gaiadr3")
    t = res[0]
    t["source_id"] = t["Source"]; t["phot_g_mean_mag"] = t["Gmag"]; t["parallax"] = t["Plx"]
    t["ruwe"] = t["RUWE"]; t["non_single_star"] = t["NSS"]; t["sep"] = t["_r"] * (60.0 if t["_r"].unit and "arcmin" in str(t["_r"].unit) else 1.0)
    t.sort("phot_g_mean_mag")
    return t


def implied_period_days(dur_h, rstar, teff, b=0.0):
    # mass from rough main-sequence relation; density in solar units
    if not rstar or not np.isfinite(rstar):
        return None
    m = rstar if rstar < 1.5 else rstar ** 0.8  # crude
    rho = m / rstar ** 3
    # T_dur ~ 13 h (P/365d)^(1/3) rho^(-1/3) sqrt(1-b^2)
    p = 365.25 * (dur_h / (13.0 * np.sqrt(1 - b * b))) ** 3 * rho
    return float(p)


def main():
    cands = list(csv.DictReader(open(sys.argv[1])))
    nmax = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    out = []
    try:
        simbad = Simbad()
        simbad.add_votable_fields("otype", "sp_type")
    except Exception as e:
        print("SIMBAD unavailable:", repr(e)[:120], flush=True)
        simbad = None
    for c in cands[:nmax]:
        tic = int(c["tic"]); ra, dec = float(c["ra"]), float(c["dec"])
        depth = float(c["depth_ppm"]) * 1e-6
        rstar = float(c["rad"]) if c["rad"] not in ("", "None") else None
        teff = float(c["teff"]) if c["teff"] not in ("", "None") else None
        rec = dict(tic=tic, t=float(c["t"]), dur_h=float(c["dur_h"]), depth_ppm=float(c["depth_ppm"]),
                   snr=float(c["snr_red"]), tmag=float(c["tmag"]), rstar=rstar, teff=teff)
        if rstar:
            rec["rp_earth"] = round(np.sqrt(depth) * rstar * R_SUN_EARTH, 2)
            rec["P_circ_b0_d"] = implied_period_days(rec["dur_h"], rstar, teff)
        try:
            g = gaia_neighbours(ra, dec)
            gm = np.array(g["phot_g_mean_mag"], float)
            sep = np.array(g["sep"], float)
            it = int(np.nanargmin(np.where(sep < 5, gm, np.inf))) if np.any(sep < 5) else None
            flux = 10 ** (-0.4 * np.nan_to_num(gm, nan=30))
            ftot = flux[sep < 42].sum()  # ~2 TESS px
            contam = []
            for i in range(len(g)):
                if it is not None and i == it:
                    continue
                if sep[i] < 42 and flux[i] > 0:
                    need = depth * ftot / flux[i]
                    if need < 1.0:
                        contam.append(dict(sep=round(sep[i], 1), G=round(gm[i], 2), needed_depth=round(need, 3)))
            rec["gaia_target"] = None if it is None else dict(
                source_id=int(g["source_id"][it]), G=round(gm[it], 2),
                plx=float(g["parallax"][it]) if np.isfinite(g["parallax"][it]) else None,
                ruwe=float(g["ruwe"][it]) if np.isfinite(g["ruwe"][it]) else None,
                nss=int(g["non_single_star"][it]) if np.isfinite(float(g["non_single_star"][it])) else None)
            rec["possible_contaminants"] = contam
        except Exception as e:
            rec["gaia_err"] = repr(e)[:200]
        try:
            if simbad is None:
                raise RuntimeError("simbad unavailable")
            s = simbad.query_region(SkyCoord(ra, dec, unit="deg"), radius=10 * u.arcsec)
            rec["simbad"] = [] if s is None else [f'{r["main_id"]}|{r["otype"]}|{r["sp_type"]}' for r in s[:3]]
        except Exception as e:
            rec["simbad_err"] = repr(e)[:200]
        try:
            v = Vizier(columns=["Name", "Type", "Period"], vizier_server="vizier.cfa.harvard.edu").query_region(
                SkyCoord(ra, dec, unit="deg"), radius=30 * u.arcsec, catalog="B/vsx/vsx")
            rec["vsx"] = [] if not v else [f'{r["Name"]}|{r["Type"]}|{r["Period"]}' for r in v[0]]
        except Exception as e:
            rec["vsx_err"] = repr(e)[:200]
        try:
            o = Observations.query_criteria(obs_collection="TESS", dataproduct_type="timeseries",
                                            target_name=str(tic))
            rec["tess_sectors"] = sorted({int(x) for x in o["sequence_number"]})
        except Exception as e:
            rec["tess_err"] = repr(e)[:200]
        out.append(rec)
        print(json.dumps(rec, default=float), flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
