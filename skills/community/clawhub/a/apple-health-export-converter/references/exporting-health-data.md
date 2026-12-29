# Exporting Apple Health data, and reading the tables

## Export

1. On the iPhone, open Health and tap your picture (top right).
2. Scroll down, tap Export All Health Data, then Export.
3. Wait (minutes for years of Watch data), then share `export.zip` to Files, a Mac (AirDrop) or email.

The zip holds `apple_health_export/export.xml` (everything), `export_cda.xml` (a clinical summary), and folders such
as `workout-routes/` (GPX) and `electrocardiograms/` (CSV). The skill reads the first and the routes.

## The columns in daily.csv

| Column | What it is |
|---|---|
| steps, distance_km/mi, flights | Totals for the day after removing overlap between devices; a sample that crosses midnight is split by time |
| active_kcal, resting_kcal | Active and resting (basal) energy, converted to kcal |
| exercise_min, stand_hours | The Exercise and Stand rings |
| resting_hr, walking_hr | Apple's daily estimates |
| avg_hr, min_hr, max_hr | From every heart-rate sample that day (workouts included) |
| hrv_ms | Heart rate variability (SDNN), average of the day's readings |
| spo2_pct, resp_rate, vo2max | Blood oxygen (%), breathing rate (per minute), cardio fitness |
| weight_kg/lb, body_fat_pct | The last reading of the day |
| sleep_h | Time asleep in the night that ended that day (samples under four hours apart are one night); core, deep and REM split it by stage (Watch only) |
| awake_h, in_bed_h | Time awake during the night, and time in bed if a source records it |
| workouts | Number of workouts that started that day |

Empty cells mean no data that day, not zero.

In `workouts.csv`, `indoor_outdoor` comes from the workout's HKIndoorWorkout entry and is empty when the workout
didn't record one.

## Charting

- Excel: select the date column and one value column, Insert, Line chart. For weight or resting heart rate, a
  7-day moving average (Trendline, Moving average, period 7) smooths daily noise.
- Google Sheets: Insert, Chart; set the X axis to `date`.
- `monthly.csv` is already summarised for year-on-year comparison.

## Why the steps differ from other apps

Adding every device's steps double-counts walks the Watch and the iPhone both saw. This skill counts overlapping
time from the most trusted source only (Watch, then iPhone, then other apps) and spreads each sample's value evenly
over its time. That is its own method, not Apple's, so daily totals should be close to the Health app's but can
differ a little. If another app (Garmin, Fitbit sync) should win, use `--prefer`.
