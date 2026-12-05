""""Is it already known?" check on ExoFOP for one or more TIC IDs (public, no login).

Usage: python -I exofop_target.py <tic> [<tic> ...]
Prints TOIs (with dispositions), CTOIs, uploaded files (who/when/what), observing notes,
and counts of ground imaging/spectroscopy/time series. Run it on EVERY candidate before
calling anything new: catalogs lag, and other people upload single transits, periods
and follow-up as files and notes that never reach the TOI/CTOI tables.
"""
import csv
import io
import json
import sys
import urllib.request

BASE = "https://exofop.ipac.caltech.edu/tess"
UA = {"User-Agent": "astro-hunt-skill/1.0"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for tic in sys.argv[1:]:
        d = json.loads(get(f"{BASE}/target.php?id={tic}&json"))
        names = d.get("basic_info", {}).get("star_names", "")
        print(f"===== TIC {tic}  ({names[:120]})")
        for t in d.get("tois", []):
            print(f"  TOI {t.get('toi')}: TESS {t.get('disp_tess')}, TFOPWG {t.get('disp_tfop')}, sectors {t.get('sector')}, "
                  f"modified {t.get('date')}  notes: {t.get('notes', '')[:100]}")
        for c in d.get("ctois", []):
            print("  CTOI", {k: v for k, v in c.items() if v}.__repr__()[:300])
        print("  counts:", {k: len(d.get(k, [])) for k in ("files", "imaging", "spectroscopy", "time_series",
                                                           "planet_parameters", "stellar_companions")})
        for f in sorted(d.get("files", []), key=lambda f: f.get("fdate", ""), reverse=True)[:15]:
            print(f"  file {f.get('fdate', '')[:10]} {f.get('fuser', ''):14s} {f.get('ftype', ''):11s} "
                  f"{f.get('ftoi', '') or '':10s} {f.get('fdesc', '')[:90]}")
        notes = list(csv.DictReader(io.StringIO(get(f"{BASE}/download_obsnotes.php?tid={tic}"))))
        for n in notes[:10]:
            print(f"  note {n.get('Lastmod', '')[:10]} {n.get('Username', ''):14s} {n.get('notes', '')[:150]}")
        for p in d.get("planet_parameters", []):
            if p.get("per"):
                print(f"  planet params ({p.get('prov')}): P={p.get('per')} T0={p.get('epoch')} depth={p.get('dep')} "
                      f"dur={p.get('dur')} user={p.get('pp_user', p.get('user', ''))}")


if __name__ == "__main__":
    main()
