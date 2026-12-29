---
name: apple-health-export-converter
description: Convert an Apple Health export.zip into Excel-ready CSVs of daily steps, sleep, heart rate and weight, a workout log and GPX routes, with iPhone and Watch duplicates removed.
summary: "Apple Health export to CSV: turn export.zip into daily tables of steps, sleep stages, heart rate, HRV and weight, a workout log and GPX routes, with iPhone and Watch duplicates removed."
version: "1.0.1"
license: MIT
tags: ["health", "fitness", "personal", "data", "file-conversion", "productivity"]
keywords: ["apple health export", "apple health to csv", "export.xml", "apple health to excel", "apple watch data", "sleep data export", "heart rate export", "steps csv", "workout routes gpx", "healthkit export"]
use_cases:
  - "Open my Apple Health export in Excel"
  - "Chart my sleep and resting heart rate over the last year"
  - "Get my Apple Watch workout routes as GPX files"
  - "Export daily steps without the iPhone and Watch counting twice"
  - "Give my doctor a table of weight and blood pressure readings"
---

# Apple Health export converter

Apple Health's "Export All Health Data" gives a zip with one huge XML file. This skill turns it into tables people
can open in Excel, Numbers or Google Sheets, and saves each outdoor workout's route as GPX. Runs offline with the
standard library and streams the file, so multi-gigabyte exports work; nothing is uploaded.

- **Reads**: `export.zip`, the unzipped `apple_health_export` folder or `export.xml`, from any iOS version (old and
  new workout layouts), with samples from Apple Watch, iPhone and connected apps (Garmin, Oura, Withings, scales).
- **De-duplicates** steps, distance, flights and energy by source priority: when the Watch and the iPhone both
  counted the same minutes, only the more trusted device counts (Watch, then iPhone, then apps; `--prefer` changes
  the order). This is the skill's own method, not a copy of Apple's, so totals can differ a little from the Health
  app's. A sample that crosses midnight is split between the days in proportion to time, and exact duplicate
  samples (same type, source, times and value) are dropped. The report shows the before and after totals.
- **Writes**:
  - `daily.csv`: steps, distance, flights, active and resting energy, exercise minutes, stand hours, resting /
    average / min / max / walking heart rate, HRV, blood oxygen, breathing rate, VO2 max, weight, body fat, sleep
    (total, core, deep, REM, awake, in bed) and workouts, one row per day.
  - `workouts.csv`: type, indoor or outdoor (when the workout recorded it), start, end, duration, distance, energy,
    average and max heart rate, source, route file.
  - `monthly.csv`: averages and totals per month.
  - `routes/<date> <type>.gpx` for workouts with a route.
  - `raw-<Type>.csv` for any type asked for with `--raw` (every sample, e.g. `--raw HeartRate`).
  - `health-report.md`: date range, sources, the most common data types and the de-duplication check.

Use it when someone wants their Apple Health data in a spreadsheet, wants to chart sleep, steps or weight over
time, needs numbers for a doctor, coach or study, wants workout routes for Strava or Komoot, or is leaving Apple.

## Steps

1. **Get the export.** On the iPhone: Health app, profile picture, Export All Health Data, then AirDrop, Files or
   email the `export.zip` (`references/exporting-health-data.md`). It can take several minutes.
2. **Convert.**
   `python scripts/health_export.py export.zip --out health-export`
   Options: `--from` / `--to` (YYYY-MM-DD), `--units imperial` (miles and pounds), `--prefer "Garmin Connect"` (trust a
   source first), `--raw TypeName` (repeatable), `--no-routes`.
3. **Read `health-report.md`**: check the date range and the step totals before and after de-duplication. A very
   large drop means two devices were counting the same walks, which is expected. Missing types are listed.
4. **Hand over** the CSVs. For charts, say which columns to plot (`references/exporting-health-data.md` explains
   them). To upload routes to Strava, or merge and trim them, use the GPX, FIT and TCX Converter skill.

## Rules

- Don't diagnose or give medical advice from the numbers. Describe what the data shows and suggest a professional
  for health questions.
- Health data is sensitive: keep outputs on the person's computer, and use the date filters if only part is needed.
- Sleep samples less than four hours apart form one night, counted on the day it ends (the day you wake up), from
  the most trusted source for each stage (so a phone's "in bed" doesn't add to the Watch's sleep stages).
- Times are as the phone recorded them, in the time zone it was in. Travel days can look short or long.

## Files

- `scripts/health_read.py`: streaming reader for export.zip/xml (records, workouts, activity rings, routes).
- `scripts/health_export.py`: daily/workout/monthly tables, routes, raw exports and the report.
- `scripts/health_merge.py`: de-duplication by source priority, splitting samples at midnight, grouping sleep into nights.
- `references/exporting-health-data.md`: how to export, what each column means, and charting tips.
- `examples/two_days/`: an invented export.xml and the tables it produces.

## Works well with

Other skills by the same author, on Agensi:
- **GPX, FIT and TCX Converter: Merge, Split and Fix Workouts**: for the routes this exports (Strava uploads, merging, privacy zones).
- **Mileage Log for Taxes: IRS and HMRC from Timeline and GPX**: for business trips rather than workouts.
