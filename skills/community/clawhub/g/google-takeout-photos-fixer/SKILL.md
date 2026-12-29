---
name: google-takeout-photos-fixer
description: Fix wrong dates on a Google Photos Takeout. Matches photos and videos to their JSON sidecars, restores dates and GPS, and sorts copies into year folders, offline.
summary: "Google Takeout photos fixer: match every photo and video to its JSON sidecar, restore the real dates and GPS, and sort copies into year folders for Apple Photos, Immich or a drive."
version: "1.0.1"
license: MIT
tags: ["photos", "personal", "file-conversion", "data", "cleanup", "productivity"]
keywords: ["google takeout photos", "google photos takeout json", "takeout dates wrong", "supplemental-metadata json", "google photos export", "fix photo dates", "exif date", "move google photos to icloud", "google photos to immich", "photo metadata"]
use_cases:
  - "Fix the dates on photos downloaded from Google Photos with Takeout"
  - "Move my Google Photos library to Apple Photos with the right dates"
  - "Put the location back into photos from a Google Takeout"
  - "Sort a Google Photos Takeout into folders by year"
  - "Find out why some Takeout photos have no date"
---

# Google Takeout photos fixer

A Google Photos Takeout gives every file today's date and puts the real date and place in separate `.json`
files, so photo apps show years of pictures as taken on the download day. This skill puts the dates back. It
writes fixed copies and never changes the Takeout. Runs offline with the standard library.

- **Reads**: the Takeout `.zip` parts (all of them at once, because sidecars and photos often land in different
  parts) or the extracted folder, in any language Google names the folders in.
- **Matches** each photo or video to its sidecar through Google's naming quirks: `.json` vs
  `.supplemental-metadata.json` and its shortened forms (`.supplemental-me.json`), long names cut short, copy
  numbers in odd places (`IMG.jpg(1).json` for `IMG(1).jpg`), `-edited` copies, and the video half of Live and
  Motion photos (including Pixel `PXL_....MP` files). With no sidecar it uses the camera's EXIF date, then a date in the file name
  (`PXL_20230101_101010`, `IMG-20200101-WA0001`, screenshots).
- **Writes**: copies with the right file date; an EXIF date (with time-zone offset) and GPS in JPEGs that had no
  EXIF, and the date alone in JPEGs whose EXIF had no date; the creation time in MP4/MOV videos that had none.
  Copies go into `2019/`, `2019/2019-06/`, the original album folders or one folder. Photos that appear in an album
  and a year folder are kept once, except with `--layout albums`, where every album keeps its own copy.
- **Reports**: `takeout-report.md` (where each date came from, EXIF and video fixes, camera dates that disagree
  with Google's, sidecars with no photo, files with no date, and a
  warning when many files have no sidecar, which usually means a missing zip part) and `takeout-files.csv` (one row per file).

Use it when someone has downloaded Google Photos through Takeout and the dates are wrong, wants to move to Apple
Photos, iCloud, Immich, a NAS, an external drive or another cloud, or wants their library sorted by year.

## Steps

1. **Get all the parts.** Ask how many zips Takeout made (`takeout-...-001.zip`, `-002.zip`...) and use all of them;
   missing parts are the main cause of "sidecar with no photo". There is no need to unzip them.
2. **Check the time zone.** EXIF times have no time zone, so the skill writes local times for `--tz` (default: this
   computer's zone, with the daylight-saving offset that applied on each photo's date) and stores the offset. If the photos were mostly taken elsewhere, ask, and pass `--tz Area/City`.
3. **Try a dry run on a big library** to see the counts:
   `python scripts/takeout_fix.py takeout-*.zip --out "Photos fixed" --dry-run`
4. **Run it.**
   `python scripts/takeout_fix.py takeout-001.zip takeout-002.zip --out "Photos fixed"`
   Options: `--layout year|year-month|albums|flat`, `--no-gps` (leave locations out), `--keep-duplicates`.
   It needs free disk space about the size of the library.
5. **Read the report** and pass on: how many dates came from sidecars, the camera, file names or nowhere; camera
   dates far from Google's (usually a camera clock that was never set); sidecars with no photo (a missing zip
   part). Then they import the output folder into their photo app.

## Rules

- Never edit the Takeout itself; work on copies.
- Existing camera EXIF is never rewritten in place (moving it can corrupt maker notes and edits). Photos with a
  camera date keep it, and get Google's date as the file date; the report lists any that disagree by over two days.
  When the EXIF has no date, the date goes into new copies of its directories appended after it, so no existing byte
  moves; if that can't be done safely, the report lists the file as left unchanged.
- HEIC, PNG, RAW and other formats get the right file date only; most photo apps read that when there is no EXIF.
- Locations are personal: mention `--no-gps` if the photos will be shared.

## Files

- `scripts/takeout_fix.py`: reads zips and folders, matches sidecars, works out dates, writes copies and the report.
- `scripts/media_meta.py`: JPEG EXIF read and write (date, offset, GPS) and MP4/MOV creation time.
- `references/takeout-guide.md`: requesting a Takeout, what's in it, importing into Apple Photos, Immich and others.
- `examples/sample_run/`: the report and file list from a run on an invented two-part Takeout.

## Works well with

Other skills by the same author, on Agensi:
- **WhatsApp Chat Export to PDF, HTML and CSV**: for the chat photos that never reached Google Photos.
- **GPX, FIT and TCX Converter: Merge, Split and Fix Workouts**: for the walks and rides behind the photos.
