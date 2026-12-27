#!/usr/bin/env python3
"""Fix dates on a Google Photos Takeout: match every photo and video to its JSON sidecar (all of Google's naming
quirks), then write copies with the right file date, an EXIF date and GPS for JPEGs that have no EXIF, and the
creation time for videos that have none. Sorts copies into year folders. The Takeout itself is never changed.

    python takeout_fix.py takeout-001.zip takeout-002.zip --out "Photos fixed"
    python takeout_fix.py "Takeout/Google Photos" --out fixed --layout year-month --tz Europe/London
    python takeout_fix.py takeout-*.zip --out fixed --dry-run          # report only

Options: --layout year|year-month|albums|flat (default year), --tz ZONE for EXIF local times (default: this
computer's zone), --no-gps, --keep-duplicates (albums repeat photos; default keeps one copy).
"""
import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from media_meta import build_exif, exif_date, jpeg_add_exif, jpeg_exif, mp4_created, mp4_set_created  # noqa: E402

MEDIA = {".jpg", ".jpeg", ".png", ".gif", ".heic", ".heif", ".webp", ".bmp", ".tif", ".tiff", ".dng", ".raw", ".cr2",
         ".nef", ".arw", ".mp4", ".mov", ".m4v", ".3gp", ".avi", ".mkv", ".mts", ".wmv", ".mpg", ".webm"}
VIDEO_ATOMS = {".mp4", ".mov", ".m4v", ".3gp"}
EDITED = re.compile(r"-(edited|bearbeitet|modifié|editado|modificato|bewerkt|redigerad|edytowane|編集済み|已编辑)$", re.I)
DUP = re.compile(r"^(.*)\((\d+)\)$")
NAME_DATES = [  # (regex on the file stem, has time)
    (re.compile(r"(?:IMG|VID|PXL|MVIMG|PANO|BURST|Screenshot|Screen Shot|Snapchat)?[_ -]*(20\d\d)[-_]?(\d\d)[-_]?(\d\d)[_ -]+(\d\d)[-_.]?(\d\d)[-_.]?(\d\d)"), True),
    (re.compile(r"(?:IMG|VID|AUD|PTT|DOC|STK)-(20\d\d)(\d\d)(\d\d)-WA\d+"), False),  # WhatsApp: date only
    (re.compile(r"(?<!\d)(20\d\d)-(\d\d)-(\d\d)(?!\d)"), False),
]


class Source:
    """Files from folders and zips, addressed by their path inside 'Google Photos'."""

    def __init__(self, inputs):
        self.items = {}  # rel path -> (zipfile or None, real path or member)
        for p in inputs:
            if os.path.isdir(p):
                for root, _, files in os.walk(p):
                    for f in files:
                        full = os.path.join(root, f)
                        self._add(os.path.relpath(full, p), (None, full))
            elif zipfile.is_zipfile(p):
                z = zipfile.ZipFile(p)
                for info in z.infolist():
                    if not info.is_dir():
                        self._add(info.filename, (z, info))
            else:
                raise ValueError(f"{p}: not a folder or a zip")

    def _add(self, rel, ref):
        rel = rel.replace("\\", "/")
        m = re.search(r"(?:^|/)(?:Google Photos|Google Fotos|Google Foto|Google 相册|Google フォト)/(.+)$", rel)
        self.items[m.group(1) if m else rel] = ref

    def read(self, rel):
        z, ref = self.items[rel]
        return z.read(ref) if z else open(ref, "rb").read()

    def open(self, rel):
        z, ref = self.items[rel]
        return z.open(ref) if z else open(ref, "rb")

    def sha256(self, rel):
        h = hashlib.sha256()
        with self.open(rel) as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()

    def copy(self, rel, dest):
        with self.open(rel) as f, open(dest, "wb") as out:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                out.write(chunk)


def ext(name):
    return os.path.splitext(name)[1].lower()


def sidecar_index(src):
    """{(folder, title_lower, dup): json} from every .json sidecar that has a photoTakenTime or title."""
    idx, bad = {}, []
    for rel in src.items:
        if not rel.lower().endswith(".json") or os.path.basename(rel) in (
                "metadata.json", "print-subscriptions.json", "shared_album_comments.json", "user-generated-memory-titles.json"):
            continue
        try:
            meta = json.loads(src.read(rel).decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError):
            bad.append(rel)
            continue
        if not isinstance(meta, dict) or "title" not in meta:
            continue
        folder, fname = os.path.split(rel)
        base = fname[:-5]
        # copy numbers sit in odd places: 'IMG.jpg(1).json', 'IMG(1).jpg.json', 'IMG.jpg.supplemental-metadata(1).json'
        dm = re.search(r"\((\d+)\)", base[len(os.path.splitext(meta["title"])[0]) - 1:]) if meta.get("title") else None
        dup = int(dm.group(1)) if dm else 0
        idx[(folder, meta["title"].lower(), dup)] = meta
        idx.setdefault((folder, meta["title"].lower(), "any"), meta)
    return idx, bad


def find_sidecar(rel, idx, by_stem):
    folder, name = os.path.split(rel)
    stem, e = os.path.splitext(name)
    stem2 = EDITED.sub("", stem)
    dup = 0
    dm = DUP.match(stem2)
    if dm:
        stem2, dup = dm.group(1), int(dm.group(2))
    title = (stem2 + e).lower()
    for key in ((folder, title, dup), (folder, title, "any")):
        if key in idx:
            return idx[key], "sidecar" + (" (edited copy)" if stem2 != stem and not dm else "")
    # Google truncates long titles in some exports: match a unique title that starts the same way
    cands = [k for k in idx if k[0] == folder and k[2] == "any" and len(k[1]) >= 30 and
             (title.startswith(os.path.splitext(k[1])[0]) or os.path.splitext(k[1])[0].startswith(stem2.lower()))]
    if len(cands) == 1:
        return idx[cands[0]], "sidecar (shortened name)"
    # live photo / motion photo video shares the photo's stem
    st = by_stem.get((folder, stem2.lower()))
    if st and ext(name) in VIDEO_ATOMS:
        return st, "sidecar of the matching photo"
    return None, ""


def date_from_name(name):
    stem = os.path.splitext(os.path.basename(name))[0]
    for rx, has_time in NAME_DATES:
        m = rx.search(stem)
        if m:
            try:
                g = [int(x) for x in m.groups()]
                return datetime(*g[:3], *(g[3:6] if has_time else (12, 0, 0))), has_time
            except ValueError:
                continue
    return None, False


def local_zone(name):
    if not name:
        return datetime.now().astimezone().tzinfo
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        sys.exit(f"unknown time zone {name!r} (use names like Europe/London; on Windows: pip install tzdata)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="Takeout zips and/or extracted folders (give all parts together)")
    ap.add_argument("--out", default="photos-fixed")
    ap.add_argument("--layout", choices=["year", "year-month", "albums", "flat"], default="year")
    ap.add_argument("--tz")
    ap.add_argument("--no-gps", action="store_true")
    ap.add_argument("--keep-duplicates", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    try:
        src = Source(a.inputs)
    except ValueError as e:
        sys.exit(str(e))
    tz = local_zone(a.tz)
    idx, bad_json = sidecar_index(src)
    # year folders first, so a photo that is also in an album is kept under its year
    media = sorted((r for r in src.items if ext(r) in MEDIA),
                   key=lambda r: (not re.match(r"(Photos from|Fotos von|Photos de|Fotos de|Foto dal) \d{4}/", r), r))
    if not media:
        print("No photos or videos found. Give the Takeout zip(s) or the extracted 'Google Photos' folder.")
        return 1
    by_stem = {}
    for k, meta in idx.items():
        if k[2] == "any":
            by_stem.setdefault((k[0], os.path.splitext(k[1])[0]), meta)
    used_json, seen_hash, names = set(), {}, set()
    stats = {"sidecar": 0, "name": 0, "exif": 0, "none": 0, "exif_written": 0, "gps_written": 0, "video_time": 0,
             "kept_camera_date": 0, "dupes": 0, "far_apart": []}
    rows = []
    for rel in media:
        is_jpeg = ext(rel) in (".jpg", ".jpeg")
        data = src.read(rel) if is_jpeg else None  # big videos are streamed, never held in memory
        h = hashlib.sha256(data).hexdigest() if is_jpeg else src.sha256(rel)
        if h in seen_hash and not a.keep_duplicates:
            dm, _ = find_sidecar(rel, idx, by_stem)
            if dm:
                used_json.add(id(dm))
            stats["dupes"] += 1
            rows.append((rel, "duplicate of " + seen_hash[h], "", ""))
            continue
        seen_hash[h] = rel
        meta, how = find_sidecar(rel, idx, by_stem)
        when_utc, gps = None, None
        if meta:
            ts = int((meta.get("photoTakenTime") or meta.get("creationTime") or {}).get("timestamp", 0) or 0)
            if ts > 0:
                when_utc = datetime.fromtimestamp(ts, timezone.utc)
                used_json.add(id(meta))
            g = meta.get("geoDataExif") or meta.get("geoData") or {}
            if g.get("latitude") or g.get("longitude"):
                gps = (g["latitude"], g["longitude"], g.get("altitude"))
        cam = None
        if ext(rel) in (".jpg", ".jpeg"):
            tiff = jpeg_exif(data)
            cam = exif_date(tiff) if tiff else None
        if when_utc:
            stats["sidecar"] += 1
        else:
            nd, _ = date_from_name(rel)
            if cam:
                when_utc, how = cam.replace(tzinfo=tz).astimezone(timezone.utc), "camera date (no sidecar)"
                stats["exif"] += 1
            elif nd:
                when_utc, how = nd.replace(tzinfo=tz).astimezone(timezone.utc), "date in the file name"
                stats["name"] += 1
            else:
                stats["none"] += 1
                how = "no date found"
        if a.layout == "albums":
            sub = os.path.dirname(rel)
        elif a.layout == "flat" or not when_utc:
            sub = "" if when_utc else "No date"
        else:
            loc = when_utc.astimezone(tz)
            sub = f"{loc:%Y}" if a.layout == "year" else f"{loc:%Y}/{loc:%Y-%m}"
        name = os.path.basename(rel)
        target = os.path.join(sub, name)
        k = 2
        while target.lower() in names:
            stem, e = os.path.splitext(name)
            target = os.path.join(sub, f"{stem} ({k}){e}")
            k += 1
        names.add(target.lower())
        notes = []
        if ext(rel) in (".jpg", ".jpeg") and when_utc:
            if jpeg_exif(data) is None:
                loc = when_utc.astimezone(tz)
                off = int(loc.utcoffset().total_seconds() // 60)
                g = None if a.no_gps or not gps else gps
                data = jpeg_add_exif(data, build_exif(loc.replace(tzinfo=None), off, *(g or (None, None, None))))
                stats["exif_written"] += 1
                notes.append("EXIF date added")
                if g:
                    stats["gps_written"] += 1
                    notes.append("GPS added")
            elif cam:
                stats["kept_camera_date"] += 1
                diff = abs((cam.replace(tzinfo=tz).astimezone(timezone.utc) - when_utc).total_seconds())
                if diff > 86400 * 2:
                    stats["far_apart"].append((rel, cam.isoformat(sep=" "), when_utc.astimezone(tz).isoformat(sep=" ")[:19]))
        rows.append((rel, how, target if not a.dry_run else "", "; ".join(notes)))
        if a.dry_run:
            continue
        dest = os.path.join(a.out, target)
        os.makedirs(os.path.dirname(dest) or a.out, exist_ok=True)
        if is_jpeg:
            open(dest, "wb").write(data)
        else:
            src.copy(rel, dest)
        if ext(rel) in VIDEO_ATOMS and when_utc:
            try:
                created = mp4_created(dest)
                if created is None or created.year < 1971:
                    if mp4_set_created(dest, when_utc):
                        stats["video_time"] += 1
            except (OSError, ValueError):
                pass
        if when_utc:
            t = when_utc.timestamp()
            os.utime(dest, (t, t))
    unused = [k for k, m in idx.items() if k[2] == "any" and id(m) not in used_json]
    os.makedirs(a.out, exist_ok=True)
    rep = ["# Google Takeout photos report", "",
           f"{len(media)} photos and videos found; {len(media) - stats['dupes']} written"
           + (" (dry run: nothing written)" if a.dry_run else f" to `{a.out}`") + f", sorted by {a.layout}.", "",
           "| Date came from | Files |", "|---|---|",
           f"| Google's JSON sidecar | {stats['sidecar']} |", f"| The camera's own EXIF date | {stats['exif']} |",
           f"| A date in the file name | {stats['name']} |", f"| Nothing (in 'No date') | {stats['none']} |", "",
           f"- EXIF date added to {stats['exif_written']} JPEGs that had none (GPS added to {stats['gps_written']}); "
           f"{stats['kept_camera_date']} JPEGs kept the camera's own EXIF.",
           f"- Video creation time set on {stats['video_time']} videos that had none.",
           f"- Duplicates skipped (the same photo in an album and a year folder): {stats['dupes']}.",
           f"- Times written in {getattr(tz, 'key', None) or datetime.now().astimezone().tzname()} (EXIF has no time zone; "
           "the offset is stored too)."]
    if stats["far_apart"]:
        rep += ["", "## Camera date and Google's date disagree by more than two days", "",
                "Usually the camera's clock was wrong, or the date was edited in Google Photos. The camera's EXIF was kept; "
                "the file date follows Google.", "", "| File | Camera | Google |", "|---|---|---|"]
        rep += [f"| {r} | {c} | {g} |" for r, c, g in stats["far_apart"][:200]]
    if unused:
        rep += ["", f"## {len(unused)} sidecars with no photo", "",
                "Takeout splits big libraries across several zips; give all of them together. Otherwise the photo may "
                "have been deleted before the export.", ""] + [f"- {k[0]}/{idx[k]['title']}" for k in unused[:100]]
    nod = [r for r in rows if r[1] == "no date found"]
    if nod:
        rep += ["", "## No date found", ""] + [f"- {r[0]}" for r in nod[:200]]
    if bad_json:
        rep += ["", "## Unreadable JSON files", ""] + [f"- {b}" for b in bad_json[:50]]
    open(os.path.join(a.out, "takeout-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    import csv
    with open(os.path.join(a.out, "takeout-files.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["takeout_path", "date_from", "written_as", "changes"])
        w.writerows(rows)
    print(f"{len(media)} files: {stats['sidecar']} dated from sidecars, {stats['exif']} from EXIF, {stats['name']} from "
          f"names, {stats['none']} undated; {stats['dupes']} duplicates skipped -> {a.out}/"
          + (" (dry run)" if a.dry_run else ""))
    if unused:
        print(f"{len(unused)} sidecars had no photo: are all the Takeout zips included?")
    return 0


if __name__ == "__main__":
    sys.exit(main())
