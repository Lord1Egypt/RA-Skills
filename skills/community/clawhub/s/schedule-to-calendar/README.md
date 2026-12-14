# Schedule to Calendar: PDF, Photo or Spreadsheet to ICS

An agent skill that turns any schedule into a calendar file you can import into Google Calendar, Apple Calendar
or Outlook: school and class timetables, staff shift rotas, sports fixtures, conference agendas, booking
confirmations, appointment cards, club programmes.

Give your AI agent a PDF, photo, screenshot, Excel or CSV file, Word document, web page, email or pasted text. It
reads the dates, asks about anything unclear (the year, the date order, the time zone, whose shifts), and gives
you:

- a `.ics` calendar file, checked before you import it
- a review table listing every event, with anything that needs checking flagged
- optionally, Google Calendar or Outlook CSV files, or one calendar per person for a rota

## What it gets right

- **Repeats**: "every Wednesday until 31 March, except half term" becomes one repeating event with the skipped
  week, not 12 loose copies.
- **Time zones and clock changes**: a 10:30 kick-off stays 10:30 after the clocks go forward, a flight departs
  in London time and lands in Chicago time, and an overnight shift across the clock change is shown as 7 hours, not 8.
- **Date mix-ups**: if the schedule says "Sat 9 Jan" and the date written down falls on another weekday, the build
  stops. That catches day/month swaps and wrong years.
- **Broken calendar files**: `check_ics.py` explains why an `.ics` from another app won't import or shows
  wrong times, including Windows time zone names that only Outlook understands.

## Install

Claude Code (personal skills folder):

```bash
git clone https://github.com/ecrooks265/schedule-to-calendar ~/.claude/skills/schedule-to-calendar
```

Any agent that supports skills, via the skills CLI:

```bash
npx skills add ecrooks265/schedule-to-calendar
```

Or load it from Agensi through the Agensi MCP server. In the Claude app, upload the folder as a skill.

Requirements: Python 3.9 or later, standard library only. On Windows, run `pip install tzdata` once for time
zones. `pypdf` is used for text PDFs when installed.

## Use

Ask your agent, for example:

- "Put this timetable into my Google Calendar" (attach the PDF or photo)
- "Make each person's shifts from this rota into their own calendar file"
- "Add these fixtures to my calendar with a reminder an hour before"
- "Why won't this .ics import into Outlook?"

The scripts can also be run by hand:

```bash
python3 scripts/read_sources.py rota.xlsx fixtures.pdf booking.eml
python3 scripts/build_calendar.py events.json --out schedule.ics --csv google --split-by who
python3 scripts/check_ics.py schedule.ics --list
```

`events.json` is described in `references/events-format.md`; import steps for each app are in
`references/import-guide.md`. Worked examples are in `examples/`.

## Tests

`tests/run_tests.py` runs 28 checks on eight invented schedules in different formats, and compares every time
and repeat with two independent libraries (`pip install icalendar recurring-ical-events python-dateutil`; the
test fixtures need `openpyxl reportlab python-docx pillow` to generate: `python3 tests/make_fixtures.py`).

MIT licence.
