#!/usr/bin/env python3
"""Fix dates on a Google Photos Takeout: match every photo and video to its JSON sidecar (all of Google's naming
quirks), then write copies with the right file date, an EXIF date and GPS for JPEGs that have no EXIF, and the
creation time for videos that have none. Sorts copies into year folders. The Takeout itself is never changed.

    python takeout_fix.py takeout-001.zip takeout-002.zip --out "Photos fixed"
    python takeout_fix.py "Takeout/Google Photos" --out fixed --layout year-month --tz Europe/London
    python takeout_fix.py takeout-*.zip --out fixed --dry-run          # report only

Options: --layout year|year-month|albums|flat (default year), --tz ZONE for EXIF local times (default: this
computer's zone, with each date's own daylight-saving offset), --no-gps, --keep-duplicates (albums repeat photos;
default keeps one copy, except that --layout albums gives every album its own copy).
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
from media_meta import (build_exif, date_from_name, exif_date, jpeg_add_exif, jpeg_exif, jpeg_set_exif,  # noqa: E402
                        local_of, local_zone, mp4_created, mp4_set_created, tiff_add_date, utc_of, zone_label)

MEDIA = {".jpg", ".jpeg", ".png", ".gif", ".heic", ".heif", ".webp", ".bmp", ".tif", ".tiff", ".dng", ".raw", ".cr2",
         ".nef", ".arw", ".mp4", ".mov", ".m4v", ".3gp", ".avi", ".mkv", ".mts", ".wmv", ".mpg", ".webm"}
VIDEO_ATOMS = {".mp4", ".mov", ".m4v", ".3gp"}
YEAR_DIR = re.compile(r"(Photos from|Fotos von|Photos de|Fotos de|Foto dal) \d{4}/")


def is_motion(name):
    """The video half of a Pixel motion photo: 'PXL_....MP', or a camera-named file with no extension."""
    e = ext(name)
    return e == ".mp" or (e == "" and re.match(r"(PXL|MVIMG|IMG|VID)_\d{8}", os.path.basename(name)) is not None)
EDITED = re.compile(r"-(edited|bearbeitet|modifié|editado|modificato|bewerkt|redigerad|edytowane|編集済み|已编辑)$", re.I)
DUP = re.compile(r"^(.*)\((\d+)\)$")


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
    # live photo / motion photo video shares the photo's stem ('PXL_1.MP' and 'PXL_1.MP.jpg' or 'PXL_1.jpg')
    if ext(name) in VIDEO_ATOMS or is_motion(name):
        for k in (stem2.lower(), name.lower(), stem2.lower() + ".mp"):
            if (folder, k) in by_stem:
                return by_stem[(folder, k)], "sidecar of the matching photo"
    # Google truncates long titles in some exports: match a unique title that starts the same way
    cands = [k for k in idx if k[0] == folder and k[2] == "any" and len(k[1]) >= 30 and
             (title.startswith(os.path.splitext(k[1])[0]) or os.path.splitext(k[1])[0].startswith(stem2.lower()))]
    if len(cands) == 1:
        return idx[cands[0]], "sidecar (shortened name)"
    return None, ""


def sort_key(rel):
    """Year folders first (a photo also in an album is kept under its year); 'IMG.jpg' before 'IMG(1).jpg'."""
    folder, name = os.path.split(rel)
    stem, e = os.path.splitext(name)
    m = DUP.match(stem)
    return (not YEAR_DIR.match(rel), folder, (m.group(1) if m else stem).lower(), int(m.group(2)) if m else 0, e.lower(), rel)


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
    media = sorted((r for r in src.items if ext(r) in MEDIA or is_motion(r)), key=sort_key)
    if not media:
        print("No photos or videos found. Give the Takeout zip(s) or the extracted 'Google Photos' folder.")
        return 1
    by_stem = {}
    for k, meta in idx.items():
        if k[2] == "any":
            by_stem.setdefault((k[0], os.path.splitext(k[1])[0]), meta)
    used_json, seen_hash, names = set(), {}, set()
    stats = {"sidecar": 0, "name": 0, "exif": 0, "none": 0, "exif_written": 0, "gps_written": 0, "video_time": 0,
             "kept_camera_date": 0, "dupes": 0, "far_apart": [], "exif_dated": 0, "exif_left": [],
             "motion": 0, "no_sidecar": 0, "album_copies": 0}
    rows = []
    for rel in media:
        is_jpeg = ext(rel) in (".jpg", ".jpeg")
        data = src.read(rel) if is_jpeg else None  # big videos are streamed, never held in memory
        h = hashlib.sha256(data).hexdigest() if is_jpeg else src.sha256(rel)
        if a.layout == "albums" and h in seen_hash and os.path.dirname(seen_hash[h]) != os.path.dirname(rel):
            stats["album_copies"] += 1  # album layout: every album keeps its own copy
            h = (os.path.dirname(rel), h)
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
            for g in (meta.get("geoDataExif"), meta.get("geoData")):  # an all-zero geoDataExif means "none"
                if isinstance(g, dict) and (g.get("latitude") or g.get("longitude")):
                    gps = (g.get("latitude") or 0.0, g.get("longitude") or 0.0, g.get("altitude"))
                    break
        else:
            stats["no_sidecar"] += 1
        if is_motion(rel):
            stats["motion"] += 1
        cam = tiff = None
        if is_jpeg:
            tiff = jpeg_exif(data)
            cam = exif_date(tiff) if tiff else None
        if when_utc:
            stats["sidecar"] += 1
        else:
            nd, _ = date_from_name(rel)
            if cam:
                when_utc, how = utc_of(cam, tz), "camera date (no sidecar)"
                stats["exif"] += 1
            elif nd:
                when_utc, how = utc_of(nd, tz), "date in the file name"
                stats["name"] += 1
            else:
                stats["none"] += 1
                how = "no date found"
        if a.layout == "albums":
            sub = os.path.dirname(rel)
        elif a.layout == "flat" or not when_utc:
            sub = "" if when_utc else "No date"
        else:
            loc = local_of(when_utc, tz)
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
        if is_jpeg and when_utc:
            loc = local_of(when_utc, tz)
            off = int(loc.utcoffset().total_seconds() // 60)
            if tiff is None:
                g = None if a.no_gps or not gps else gps
                data = jpeg_add_exif(data, build_exif(loc.replace(tzinfo=None), off, *(g or (None, None, None))))
                stats["exif_written"] += 1
                notes.append("EXIF date added")
                if g:
                    stats["gps_written"] += 1
                    notes.append("GPS added")
            elif cam:
                stats["kept_camera_date"] += 1
                diff = abs((utc_of(cam, tz) - when_utc).total_seconds())
                if diff > 86400 * 2:
                    stats["far_apart"].append((rel, cam.isoformat(sep=" "), loc.isoformat(sep=" ")[:19]))
            else:  # EXIF without a date: add one, leaving the existing EXIF bytes where they are
                new = tiff_add_date(tiff, loc.replace(tzinfo=None), off)
                fixed = jpeg_set_exif(data, new) if new else None
                if fixed:
                    data = fixed
                    stats["exif_dated"] += 1
                    notes.append("EXIF date added to the existing EXIF")
                else:
                    stats["exif_left"].append(rel)
                    notes.append("EXIF left without a date (its EXIF could not be read safely or is too large)")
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
    n_out = len(media) - stats["dupes"]
    parts_warn = ""
    if stats["no_sidecar"] >= 5 and stats["no_sidecar"] >= 0.2 * n_out:
        parts_warn = (f"{stats['no_sidecar']} of {n_out} photos and videos have no JSON sidecar. Sidecars often sit in a "
                      "different zip part from their photo: are all the Takeout parts included?")
    os.makedirs(a.out, exist_ok=True)
    rep = ["# Google Takeout photos report", "",
           f"{len(media)} photos and videos found; {n_out} written"
           + (" (dry run: nothing written)" if a.dry_run else f" to `{a.out}`") + f", sorted by {a.layout}.", "",
           "| Date came from | Files |", "|---|---|",
           f"| Google's JSON sidecar | {stats['sidecar']} |", f"| The camera's own EXIF date | {stats['exif']} |",
           f"| A date in the file name | {stats['name']} |", f"| Nothing (in 'No date') | {stats['none']} |", "",
           f"- EXIF date added to {stats['exif_written']} JPEGs that had none (GPS added to {stats['gps_written']}); "
           f"{stats['kept_camera_date']} JPEGs kept the camera's own EXIF."
           + (f" EXIF date added to {stats['exif_dated']} JPEGs whose EXIF had no date (the rest of it is unchanged)."
              if stats["exif_dated"] else ""),
           f"- Motion-photo videos (`.MP` or no extension) copied: {stats['motion']}.",
           f"- Video creation time set on {stats['video_time']} videos that had none.",
           f"- Duplicates skipped (the same photo in an album and a year folder): {stats['dupes']}."
           + (f" Album layout: {stats['album_copies']} photos are in an album and a year folder, and each folder got its "
              "own copy." if a.layout == "albums" else ""),
           f"- Times written in {zone_label(tz)} (EXIF has no time zone; the offset is stored too)."]
    if parts_warn:
        rep[2:2] = ["**Warning:** " + parts_warn, ""]
    if stats["far_apart"]:
        rep += ["", "## Camera date and Google's date disagree by more than two days", "",
                "Usually the camera's clock was wrong, or the date was edited in Google Photos. The camera's EXIF was kept; "
                "the file date follows Google.", "", "| File | Camera | Google |", "|---|---|---|"]
        rep += [f"| {r} | {c} | {g} |" for r, c, g in stats["far_apart"][:200]]
    if unused:
        rep += ["", f"## {len(unused)} sidecars with no photo", "",
                "Takeout splits big libraries across several zips; give all of them together. Otherwise the photo may "
                "have been deleted before the export.", ""] + [f"- {k[0]}/{idx[k]['title']}" for k in unused[:100]]
    if stats["exif_left"]:
        rep += ["", "## JPEGs left without an EXIF date", "", "Their EXIF couldn't be extended safely, so it was left as it "
                "was; the file date is still right.", ""] + [f"- {r}" for r in stats["exif_left"][:200]]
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
    if parts_warn:
        print(parts_warn)
    return 0


if __name__ == "__main__":
    sys.exit(main())
