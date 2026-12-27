---
name: schedule-to-calendar
description: Turn a schedule in a PDF, photo, spreadsheet, Word file, web page or email into an .ics calendar file for Google, Apple or Outlook, with time zones, repeats and a check before import.
summary: "Schedule to calendar: turn a PDF, photo, spreadsheet, email or web page of dates into an .ics file for Google Calendar, Apple Calendar or Outlook, checked before you import it."
version: "1.0.3"
license: MIT
tags: ["calendar", "productivity", "scheduling", "small-business", "personal", "ics"]
keywords: ["schedule to calendar", "pdf to calendar", "ics file", "google calendar import", "image to calendar", "timetable to calendar", "shift rota", "icalendar", "outlook calendar", "apple calendar", "class schedule", "sports fixtures", "recurring events", "csv to calendar"]
use_cases:
  - "Add a school, class or university timetable to Google Calendar from a PDF or photo"
  - "Turn a staff shift rota spreadsheet into one calendar file per person"
  - "Put a season of sports fixtures or a conference agenda into your calendar"
  - "Convert booking confirmations and appointment emails into calendar events"
  - "Check and fix an .ics file that won't import or shows the wrong times"
---

# Schedule to Calendar

For anyone who has a schedule they'd otherwise type in by hand: parents with school and club timetables,
students, shift workers and the small businesses that write rotas, coaches and team managers, event organisers,
freelancers with client bookings, travellers. You read the schedule, write each event once in a simple file,
and the scripts make a calendar file that imports into Google Calendar, Apple Calendar, Outlook and other apps,
after checking dates, times, repeats and time zones.

Scripts (Python 3.9+, standard library; on Windows run `pip install tzdata` once for time zones):
- `scripts/read_sources.py`: text and tables from CSV, Excel, Word, web pages, emails (with attached invites),
  PDFs with a text layer (using pypdf if installed) and existing `.ics` files, with row numbers. Photos, screenshots and scanned PDFs: look at them directly.
- `scripts/build_calendar.py`: builds the `.ics` (and Google or Outlook CSV if wanted) from `events.json`, after
  checking every event, and writes a review table.
- `scripts/check_ics.py`: confirms any `.ics` file will import cleanly and lists every date in it.

## 1. Read the schedule

```bash
python3 scripts/read_sources.py rota.xlsx fixtures.pdf booking.eml --attachments att/
```
For images and scans, read them yourself. Work out, from the source or by asking:
- **Year**: schedules often show "Sat 9 Jan" with no year. The weekday tells you which year fits.
- **Date order**: 03/04 is 3 April in the UK and March 4 in the US. Weekday labels settle it.
- **Time zone**: where the events happen. Never assume the person's own zone for a trip or another office.
- **Whose events**: for a rota or a family schedule, which person or team each row belongs to; whether they want
  everyone's events or only theirs.
- **What to leave out**: header rows, totals, "TBC" rows (ask, or add as tentative), lunch breaks if unwanted.
If the source is ambiguous and the person is there, ask once with all the questions together. If not, choose the
most likely reading, say so, and mark those events in the review table.

## 2. Write events.json

Follow `references/events-format.md`. One event per row of the source, in the source's own words for titles.
- Fill `weekday_label` whenever the source prints a weekday: the build stops on any mismatch, which catches
  wrong years and day/month swaps.
- Use `repeat` only when the source states a pattern ("every Tuesday until 30 June", "first Monday of the
  month"), with `except` for stated gaps (half term, holidays). Otherwise list every date: a list of dated rows is
  not a pattern, even if it looks like one.
- Overnight shifts: write the real end ("22:00" to "06:00" on the same date is read as ending next morning).
- Put the source location (file, page, row) in `source`, and anything you assumed in `check`: it shows in the
  review table's Check column so the person sees it before importing.
- Common cases: "a reminder the day before" is `1440`; "until late" or no end time: pick a sensible end, say so
  in `check`; "times TBC": an all-day `tentative` event with `check` saying times are to be confirmed; a bare web
  link: write it as `url`, adding the https prefix.

## 3. Build and check

```bash
python3 scripts/build_calendar.py events.json --out schedule.ics [--csv google] [--split-by who] [--only "Sam"]
python3 scripts/check_ics.py schedule.ics --list [--tz Europe/London]
```
Fix every ERROR in events.json and rebuild. Read each WARNING: an assumed end time, an overlap, a time that
doesn't exist because the clocks change, a repeat with no end. `check_ics.py` must print VALID. Count the dates it
lists against the rows in the source: they must match (repeats expanded). When the person lives in another
time zone from the events (a webinar abroad, a trip), list with `--tz <their zone>` and tell them the times
they will see, including any date where a clock change makes a time move.

## 4. Hand it over

Give the person the `.ics` file (and CSV if they asked), the review table (`schedule-review.md`) so they can
check titles, dates and times before importing, a sentence on any assumption you made, and the import steps for
their app from `references/import-guide.md`. Suggest importing into a new, separate calendar first.

Also use `check_ics.py` on its own when someone has an `.ics` that won't import or shows wrong times. To correct
or merge an existing calendar, `read_sources.py old.ics --events-json events.json` turns it back into an
editable events.json (keeping each event's ID), then rebuild.

## Works well with

Other skills by the same author, on Agensi:
- **CSV to VCF Converter: Contacts for iPhone, Google, Outlook**: for contacts: a spreadsheet of people onto a phone.
- **Merge Duplicate Contacts: VCF and CSV for Google and iPhone**: to clean an address book of duplicates.
