"""Public change detector for ExoFOP targets (and optionally a GitHub repo), no login needed.

Usage: python -I exofop_watch.py <tic>[,<tic>...] [owner/repo]
Prints ONE JSON line: {"ok": bool, "fp": {<tic>: {...}, "github": {...}}, "errors": [...]}.
The fingerprint holds file IDs + uploaders, observing-note IDs, TOI dispositions/dates, CTOI and
follow-up section hashes. Read-only and stateless: store the previous "fp" wherever your agent keeps
scheduler state and diff it (see references/community-publishing.md, "Watching after publication").
"""
import concurrent.futures as cf
import csv
import hashlib
import io
import json
import sys
import urllib.request

BASE = "https://exofop.ipac.caltech.edu/tess"
UA = {"User-Agent": "astro-hunt-watch/1.0"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def h(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:10]


def target(tic):
    d = json.loads(get(f"{BASE}/target.php?id={tic}&json"))
    out = {"files": sorted(int(f["fid"]) for f in d.get("files", []) if str(f.get("fid", "")).isdigit()),
           "fusers": sorted({f.get("fuser", "") for f in d.get("files", [])}),
           "tois": [{k: t.get(k) for k in ("toi", "disp_tess", "disp_tfop", "date", "notes", "sector")}
                    for t in d.get("tois", [])],
           "ctois": len(d.get("ctois", [])), "ctoi_h": h(d.get("ctois", []))}
    for k in ("imaging", "spectroscopy", "time_series", "planet_parameters", "stellar_companions"):
        out[k] = len(d.get(k, [])); out[k + "_h"] = h(d.get(k, []))
    return out


def notes(tic):
    rows = list(csv.DictReader(io.StringIO(get(f"{BASE}/download_obsnotes.php?tid={tic}"))))
    return {"notes": sorted((r.get("ID", ""), r.get("Username", ""), r.get("Lastmod", "")) for r in rows)}


def github(repo):
    d = json.loads(get(f"https://api.github.com/repos/{repo}"))
    return {k: d.get(k) for k in ("stargazers_count", "forks_count", "open_issues_count", "subscribers_count")}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    tics = [t for t in sys.argv[1].split(",") if t]
    repo = sys.argv[2] if len(sys.argv) > 2 else None
    fp, errors, jobs = {t: {} for t in tics}, [], {}
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for t in tics:
            jobs[ex.submit(target, t)] = ("t", t); jobs[ex.submit(notes, t)] = ("n", t)
        if repo:
            jobs[ex.submit(github, repo)] = ("g", "github")
        for fut in cf.as_completed(jobs, timeout=27):
            kind, key = jobs[fut]
            try:
                res = fut.result()
            except Exception as e:  # noqa: BLE001 - reported to the caller
                errors.append(f"{kind}:{key}:{type(e).__name__}:{str(e)[:80]}"); continue
            if kind == "g":
                fp["github"] = res
            else:
                fp[key].update(res)
    print(json.dumps({"ok": not errors, "fp": fp, "errors": errors}, separators=(",", ":")))


if __name__ == "__main__":
    main()
