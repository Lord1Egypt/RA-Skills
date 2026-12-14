# events.json format

One file per calendar. `build_calendar.py` turns it into a `.ics` file (and CSVs if asked).

```json
{
  "calendar": {
    "name": "Riverside U12 spring fixtures",
    "timezone": "Europe/London",
    "default_duration_minutes": 60,
    "default_reminders": [60]
  },
  "events": [
    {"title": "Riverside v Northgate (home)", "start": "2027-01-09T10:30", "end": "2027-01-09T12:00",
     "location": "Riverside Park, pitch 2", "weekday_label": "Sat", "source": "fixtures.pdf page 1 row 3"},
    {"title": "Training", "start": "2027-01-06T18:00", "end": "2027-01-06T19:15",
     "repeat": {"freq": "weekly", "days": ["Wed"], "until": "2027-03-31", "except": ["2027-02-17"]}},
    {"title": "Half term", "start": "2027-02-15", "end": "2027-02-19", "all_day": true}
  ]
}
```

## calendar

| Field | Meaning |
|---|---|
| `name` | Calendar name shown in apps that read it (Apple, Outlook). |
| `timezone` | IANA name for the place the schedule is for (`Europe/London`, `America/Chicago`, `Asia/Kolkata`). Never guess: ask, or take it from the source. |
| `default_duration_minutes` | Used when an event has no end; the review table flags each one. Default 60. |
| `default_reminders` | Minutes before each event, e.g. `[1440, 60]` for a day and an hour before. |

## events

| Field | Meaning |
|---|---|
| `title` | Required. Short: what and, for fixtures, home or away. |
| `start` | Required. `YYYY-MM-DD` for an all-day event, `YYYY-MM-DDTHH:MM` (24-hour, local time) otherwise. |
| `end` | Same form as `start`. For all-day events the end date is inclusive (a 3-day trip ends on its last day). An end time earlier than the start time on the same date is read as an overnight shift. |
| `duration_minutes` | Instead of `end`. |
| `all_day` | `true` for holidays, deadlines, days off, trips. |
| `timezone` | Only when this event is in a different zone from the calendar (a flight, a call with another office). |
| `end_timezone` | When the event ends in another zone, as a flight does: `start` is departure time in `timezone`, `end` is arrival time in `end_timezone`, each as printed on the ticket. |
| `location`, `description`, `url`, `category` | Optional details. `category` also lets `--split-by category` make one file per type. |
| `who` | Person, team or class the event belongs to (rotas, family schedules). Lets `--only` and `--split-by who` work and shows in the description. |
| `weekday_label` | The weekday the source prints next to the date ("Sat", "Tuesday"). The build stops if it doesn't match the date: the best guard against day/month mix-ups and wrong years. Always fill it when the source shows weekdays. |
| `status` | `confirmed` (default), `tentative`, or `cancelled`. |
| `reminders` | Minutes before, overrides the default. `[]` for none. |
| `repeat` | See below. Only when the source states a pattern ("every Wednesday until 31 March"); otherwise list each date. |
| `uid` | Keep the ID from an existing calendar when correcting it, so apps can match the events. |
| `source` | Where it came from (file, page, row). Not written to the calendar; for you. |
| `check` | Anything assumed or uncertain ("end time assumed", "year taken from the weekday"). Shown in the review table's Check column, not written to the calendar. |

## repeat

| Field | Meaning |
|---|---|
| `freq` | `daily`, `weekly`, `monthly` or `yearly`. |
| `interval` | Every N periods (`2` with weekly = fortnightly). |
| `days` | Weekdays for weekly (`["Mon", "Thu"]`), or with `nth` for monthly (`"nth": 1, "days": ["Tue"]` = first Tuesday; `-1` = last). |
| `month_day` | Monthly on a fixed date (`15`). Months without that date are skipped, as the standard requires. |
| `until` | Last date (inclusive), `YYYY-MM-DD`. Or use `count`, never both. |
| `count` | Number of times in total. |
| `except` | Dates the pattern skips (holidays, half term), `YYYY-MM-DD`. |
