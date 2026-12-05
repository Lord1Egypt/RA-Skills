"""Download the "is it already known?" catalogs into <data_dir>.

Usage: python -I fetch_catalogs.py <data_dir> [--no-eb]
Writes:
  toi.csv        ExoFOP TESS Objects of Interest (all, incl. dispositions/periods)
  ctoi.csv       ExoFOP Community TOIs
  tce_all.csv    SPOC TCE stats merged across all published single- and multi-sector runs
                 (columns ticid, tce_period, tce_time0bt, tce_duration, tce_depth, tce_model_snr)
  tce/           the raw per-run *tcestats.csv files (cached; only new ones are downloaded)
  prsa22_full.csv  Prsa et al. 2022 TESS eclipsing-binary catalog (VizieR J/ApJS/258/16), via astroquery
Refresh before every hunt: TOIs/CTOIs change weekly. The EB catalog is static.
"""
import csv
import glob
import os
import re
import sys
import urllib.request

UA = {"User-Agent": "astro-hunt-skill/1.0"}


def get(url, dest=None, timeout=300):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if dest:
        tmp = dest + ".part"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, dest)
    return data


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    d = sys.argv[1]
    os.makedirs(os.path.join(d, "tce"), exist_ok=True)

    for name, url, min_rows in (
        ("toi.csv", "https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv", 5000),
        ("ctoi.csv", "https://exofop.ipac.caltech.edu/tess/download_ctoi.php?sort=ctoi&output=csv", 1000),
    ):
        data = get(url)
        n = data.count(b"\n")
        if n < min_rows:
            print(f"WARNING {name}: only {n} rows, keeping previous file")
            continue
        with open(os.path.join(d, name), "wb") as fh:
            fh.write(data)
        print(f"{name}: {n} rows")

    page = get("https://archive.stsci.edu/tess/bulk_downloads/bulk_downloads_tce.html").decode("utf-8", "replace")
    links = sorted(set(re.findall(r'href="([^"]*tcestats\.csv)"', page, re.I)))
    new = 0
    for href in links:
        url = href if href.startswith("http") else "https://archive.stsci.edu" + href
        dest = os.path.join(d, "tce", os.path.basename(href))
        if not os.path.exists(dest) or os.path.getsize(dest) == 0:
            get(url, dest); new += 1
    cols = ["ticid", "tce_period", "tce_time0bt", "tce_duration", "tce_depth", "tce_model_snr"]
    rows = 0
    with open(os.path.join(d, "tce_all.csv"), "w", newline="") as out:
        w = csv.writer(out); w.writerow(cols)
        for p in sorted(glob.glob(os.path.join(d, "tce", "*tcestats.csv"))):
            lines = [ln for ln in open(p, encoding="utf-8", errors="ignore") if not ln.startswith("#")]
            for r in csv.DictReader(lines):
                try:
                    w.writerow([r[c] for c in cols]); rows += 1
                except KeyError:
                    break
    print(f"tce_all.csv: {rows} TCEs from {len(links)} runs ({new} newly downloaded)")

    if "--no-eb" not in sys.argv and not os.path.exists(os.path.join(d, "prsa22_full.csv")):
        from astroquery.vizier import Vizier
        for server in ("vizier.cfa.harvard.edu", "vizier.cds.unistra.fr"):
            try:
                v = Vizier(columns=["**"], row_limit=-1); v.VIZIER_SERVER = server
                t = v.get_catalogs("J/ApJS/258/16/tess-ebs")[0]
                t.write(os.path.join(d, "prsa22_full.csv"), format="csv", overwrite=True)
                print(f"prsa22_full.csv: {len(t)} EBs (from {server})")
                break
            except Exception as e:  # noqa: BLE001 - try next mirror
                print(f"VizieR {server} failed: {type(e).__name__}: {str(e)[:120]}")


if __name__ == "__main__":
    main()
