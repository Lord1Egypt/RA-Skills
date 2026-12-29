# Getting the trips and the reasons

## Google Maps Timeline (since 2024 it lives on the phone)

Google moved Timeline from the web to each phone in 2024-25. The export comes from the phone:

- **Android**: Settings, Location, Location services, Timeline, Export Timeline data. Saves `Timeline.json`.
- **iPhone**: Google Maps, your picture, Settings, Personal content, Export Timeline data. Saves `Timeline.json`
  (a different layout; the skill reads both).

Older history exported through Google Takeout (before the move) comes as monthly files such as
`Semantic Location History/2023/2023_MARCH.json`, plus a large `Records.json` of raw positions. The monthly files
have trips with distances and named places, so prefer them; `Records.json` has only points, and the skill
estimates trips from them (marked "estimated").

Timeline only has what the phone recorded with Location History on. Gaps happen when it was off, the battery
died, or the phone was in another car.

## GPS tracks

`.gpx` and `.tcx` files from a car GPS, a dashcam app, a fleet tracker or a running watch (for bike mileage). Each
track is one trip. For `.fit` files, convert them to GPX first with the GPX, FIT and TCX Converter skill.

## A work calendar for business purposes

- Google Calendar: Settings, Import & export, Export (zip of `.ics` per calendar).
- Outlook: File, Save Calendar (`.ics`), or from outlook.com: Settings, Calendar, Shared calendars, Publish, ICS link.
- Apple Calendar: File, Export.

A trip that arrives in the 90 minutes before an appointment, or leaves within 90 minutes after one ends, gets that
appointment as its business purpose. All-day and cancelled events are ignored. Repeating appointments (daily,
weekly, monthly, with skipped or moved dates) are expanded over the log period. Outlook's zone names ("Eastern
Standard Time", "GMT Standard Time", "W. Europe Standard Time" and other common ones) are understood; an unknown one
is read in the `--tz` zone and the report says so.

## A CSV log

For odometer notes or a spreadsheet already kept:

    date,from,to,miles,purpose,category
    2026-03-02,Office,Rivera Builders,14.2,Site survey,business

`km` or `distance` work instead of `miles`; `category` can be business, commute or personal; dates must be YYYY-MM-DD.

The log the skill writes (`mileage-log.csv`) reads back in, purposes included, after you edit categories.

If a source has no time zone (a CSV log), times are read in this computer's zone; Takeout and GPX times are UTC, so pass `--tz`.
