# Workout file formats, and moving them between apps

## What each format holds

| Format | Made by | Holds | Good for |
|---|---|---|---|
| FIT (.fit) | Garmin watches and bike computers, Wahoo, Coros, Zwift, Strava's own exports | Everything: positions, heart rate, cadence, power, temperature, laps, sport, device; binary | The original from a device; this skill reads it (it writes GPX, TCX, CSV or GeoJSON) |
| GPX (.gpx) | Almost every app; route planners | Positions, elevation, time; heart rate, cadence and temperature in Garmin's extension; power as `<power>` | Sharing routes and tracks; maps; Strava and Garmin uploads |
| TCX (.tcx) | Garmin Training Center, Garmin Connect, Polar, Fitbit | Time-based: heart rate, cadence, speed, power, distance; positions optional | Indoor workouts (no GPS), and apps that want heart rate and power |
| KML (.kml) | Google Earth, Google Maps, phone trackers | A line (LineString), or timed positions (gx:Track) | Seeing a track in Google Earth |
| CSV | Spreadsheets, data loggers | Whatever the columns say (time, latitude, longitude, elevation, heart rate...) | Analysis in Excel |
| GeoJSON | Web maps (Leaflet, Mapbox, QGIS) | Lines and properties; times as `coordTimes` | Putting a route on a website |

Points without a GPS position (indoor rides, treadmill runs, a tunnel) can't go in a GPX or GeoJSON: use TCX or CSV.
Points without a time can't go in a TCX (a drawn route): use GPX.

## Getting files out

- **Garmin Connect**: open the activity -> the gear (or ...) menu -> Export Original (the FIT, zipped), Export to GPX
  or Export to TCX.
- **Strava, one activity**: open it -> ... -> Export GPX (Export Original gives the file that was uploaded).
- **Strava, everything**: Settings -> My Account -> Download or Delete Your Account -> Request your archive. The zip
  has an `activities` folder (FIT, GPX or TCX files, often gzipped) and `activities.csv` naming each one. Give the
  whole zip to this skill.
- **Apple Watch / Apple Health**: Health -> profile -> Export All Health Data gives a zip with `workout-routes`
  (GPX files); heart rate isn't in those GPX files.
- **Wahoo, Coros, Polar, Suunto, Komoot**: their app or website has an export (FIT or GPX) on each activity.

## Putting files in

- **Strava**: strava.com/upload/select -> File. Strava takes FIT, TCX and GPX files of 25 MB or less, up to 25
  files at a time (15 without a subscription). If a file is bigger than 25 MB,
  `--simplify 2` shrinks it with no visible change to the map.
- **Garmin Connect**: the cloud icon (Import Data) -> choose FIT, GPX or TCX files.
- **Komoot** (website or app): Profile -> Completed activities -> Import a GPS file -> Import as Activity, then set
  the sport, date and visibility. Komoot takes GPX, TCX and FIT, one file at a time, and not KML.
- **RideWithGPS, Google Earth**: import the GPX (Google Earth also takes KML).

## Replacing an activity that's already on Strava

Strava refuses a file it thinks is a duplicate of an activity you already have, and a merged or corrected file
usually looks like one. Delete the old activity (or both halves) on Strava first, then upload the new file;
kudos and comments on the deleted activities are lost.

## Privacy: this skill and Strava's own settings

`--hide-ends` and `--hide-near` remove points from the file itself, so the hidden part is gone everywhere the file
goes. Where a track passes through a hidden zone in the middle, the track is cut there, so no line is drawn across
it. Strava also has Map Visibility (Settings -> Privacy Controls -> Map Visibility): it can hide up to a mile
around the start and end, or around an address, or the whole map, on Strava only. Using both is reasonable.

## Why distances differ between apps

Each app measures the track its own way: smoothing GPS jitter, using a wheel or foot sensor, or using the
barometer for climbing. This skill measures the straight lines between GPS points on a round Earth (haversine),
counts moving time when speed is at least 0.5 m/s, and counts climbs once they pass 3 m. Expect a few percent
difference from Strava or Garmin; the report also shows the distance the device itself recorded, if the file has it.
