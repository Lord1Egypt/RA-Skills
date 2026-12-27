---
name: gpx-fit-tcx-converter
description: Convert, merge, split, trim and fix workout files (FIT, GPX, TCX, KML, CSV, Strava exports) offline, keeping heart rate and power, with privacy zones and distance, pace and climb stats.
summary: "Convert FIT, GPX and TCX workout files from Garmin, Strava, Wahoo or Apple Watch, merge, split, trim or hide your home, offline, with heart rate and power kept."
version: "1.0.0"
license: MIT
tags: ["fitness", "running", "cycling", "gps", "strava", "file-conversion"]
keywords: ["fit to gpx", "gpx to tcx", "merge gpx files", "tcx to gpx", "strava export", "garmin fit file", "gpx converter", "split gpx", "gpx privacy zone", "fit file converter", "kml to gpx", "workout file"]
use_cases:
  - "Convert a Garmin FIT file to GPX for Strava, Komoot or a route planner"
  - "Join two halves of a ride when the bike computer's battery died"
  - "Remove the first and last few hundred metres of a run before sharing it"
  - "Turn a Strava archive download into GPX files named by activity"
  - "Get distance, pace and heart rate from a FIT or TCX file without uploading it"
---

# GPX, FIT and TCX converter

Converts and repairs GPS workout files from Garmin, Strava, Wahoo, Coros, Apple Watch exports and phone apps, on
the person's own computer, with the standard library. It reads FIT itself (checked against Garmin's FIT SDK), so
no other software is needed.

- **Reads**: FIT (Garmin, Wahoo, Coros, Zwift; damaged or cut-short files too), GPX 1.0/1.1 (tracks, routes,
  waypoints; heart rate, cadence, power and temperature extensions), TCX, KML (Google Earth tracks and lines), CSV
  with latitude/longitude or time columns, any of these gzipped (.fit.gz), and a Strava bulk-export zip.
- **Writes**: GPX 1.1 (heart rate, cadence and temperature in Garmin's extension, power as `<power>`, as Strava and
  Garmin Connect read them), TCX, CSV or GeoJSON.
- **Does**: merge files into one activity (a ride split by a flat battery), split at pauses, trim the start or end,
  hide the start and finish (or any place) for privacy, move the times, simplify a track to shrink the file, and
  report distance, moving time, pace, climb, heart rate and power.
- **Checks**: re-reads every file it writes and confirms the points, times, distance, heart rate, cadence and power
  came through.

Use it when someone wants a FIT file as GPX (or the other way round to TCX), to join or cut activities, to hide
where they live before sharing a route, to convert a whole Strava archive, or to get the numbers out of a file.

## Steps

1. **Get the files.** `references/formats.md` says how to export from Garmin Connect, Strava (one activity or the
   whole archive), Apple Health and others, and how to upload the result.
2. **Look first** when unsure what's in a file: `python3 scripts/workout.py ride.fit --stats` prints distance,
   elapsed and moving time, pace, speed, climb, heart rate and power, and writes nothing.
3. **Run** what was asked:
   ```bash
   python3 scripts/workout.py ride.fit --to gpx --out ride.gpx
   python3 scripts/workout.py part1.fit part2.fit --merge --to gpx --out ride.gpx
   python3 scripts/workout.py run.gpx --hide-ends 300 --to gpx --out run-shared.gpx
   python3 scripts/workout.py run.gpx --hide-near 51.5007,-0.1246,250 --to gpx
   python3 scripts/workout.py long.gpx --split-gap 30 --split-files --to gpx --out parts/
   python3 scripts/workout.py run.tcx --trim-start +2m --trim-end -90s --to tcx --out run-trimmed.tcx
   python3 scripts/workout.py export_12345678.zip --to gpx --out strava-gpx/
   ```
   - `--to`: gpx (default), tcx, csv, geojson.
   - `--merge`: one activity from all inputs, in time order; each input stays its own segment.
   - `--trim-start` / `--trim-end`: an ISO time (2026-05-03T07:31:00Z), or minutes/seconds from the start (+2m)
     or from the end (-90s).
   - `--hide-ends M` drops everything within M metres of the start and finish; `--hide-near LAT,LON,M` drops
     everything within M metres of a place (ask for the place; never guess someone's home). Where the track passes
     through the zone mid-way, it is cut there so no line is drawn across it; the report gives the nearest point
     left. Mention Strava's own Map Visibility setting too (`references/formats.md`).
   - `--split-gap MIN` starts a new segment after a pause that long; add `--split-files` for one file per part.
   - `--shift SECONDS` (e.g. -3600 for one hour earlier) or `--start TIME` fix a watch set to the wrong time zone
     or date. `--start` needs the time zone (2026-05-03T09:30:00+02:00, or Z for UTC), because apps show local
     time; when the person says "it shows 10:30 but I started at 9:30", `--shift -3600` is simplest.
   - `--simplify M` keeps the shape within M metres with far fewer points (for a file too big to upload: 2 to 5).
   - `--name`, `--sport` set them in the output.
4. **Read the report** (`<output>-report.md`, or `workouts-report.md` in the folder) and tell the person:
   - the numbers in plain words (distance in km and miles, time, pace or speed, climb, heart rate);
   - what was changed;
   - the "Check" line ("Every output file was read back...", or the problems found);
   - the notes that matter: files that couldn't be read, damaged files read as far as they go, indoor activities
     (no GPS) that can't be a GPX, a device distance that differs from the GPS distance, overlapping inputs.
5. **Say how to upload it** if they want it in Strava, Garmin Connect or Komoot (`references/formats.md`). If the
   activity is already on Strava (a merged or corrected version), they must delete the old one first.

## What the numbers mean

- **Distance** is measured along the GPS points (haversine). The device's own distance, from a wheel or foot
  sensor, can differ; the report shows both when they differ by more than 3%.
- **Moving time** counts the time spent at 0.5 m/s or faster; **elapsed** is first point to last.
- **Climb** counts rises and falls once they pass 3 m, which ignores GPS jitter. Strava and Garmin smooth
  differently, so expect a few percent difference.

## Limits

- Writes GPX, TCX, CSV and GeoJSON, not FIT. To get a FIT file into Strava or Garmin Connect, upload the FIT itself.
- An activity with no GPS positions (indoor, treadmill) is written as TCX even when GPX was asked for, and the
  report says so; one with no times (a drawn route) is written as GPX when TCX was asked for.
- Laps, workouts, swim lengths and FIT developer fields aren't carried into the output.
- Privacy options drop points; they don't move them. Check the result on a map before sharing.
