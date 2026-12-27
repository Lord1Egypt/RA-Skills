---
name: in-panchang-calendar-export
description: Make an .ics file of festivals and vrats for a year to import into Google Calendar (festival calendar, panchang, tyohar, ics).
homepage: https://calendar.google.com/calendar/ical/en.indian%23holiday%40group.v.calendar.google.com/public/basic.ics
metadata:
  {
    "openclaw": { "emoji": "🗓️" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["en", "hi"],
        "users": ["families", "salaried"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Export festival calendar to phone

## When to use

- "2027 festival calendar bhejo"
- "panchang calendar ics"

## What you need

The year, the city (for sunrise-based dates), the festivals or vrats wanted (for example Ekadashi, Sankashti, Purnima), and the region or tradition.

## Steps

1. Start from the Google India holiday feed https://calendar.google.com/calendar/ical/en.indian%23holiday%40group.v.calendar.google.com/public/basic.ics with web_fetch as a baseline; if it fails, build only from the user's list.
2. Compute tithi-based dates locally from an ephemeris for the user's city; label each date 'computed, confirm in a local panchang' because regions follow different calendars (amanta or purnimanta).
3. Write an .ics file with one all-day VEVENT per festival (SUMMARY, DTSTART as DATE, a short DESCRIPTION), saved in the task folder under a name you build from the year, not from user text.
4. Tell the user how to import it: Google Calendar on the web, Settings, Import & export, Import. Do not add events to their calendar yourself.
5. Ask before adding vrat reminders; do not include Eid or other moon-sighting dates as fixed, mark them 'subject to moon sighting'.

## Privacy

Do not keep the city beyond the file.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
Say the file name and number of events, then three sample entries and the import steps.

## Sources

https://calendar.google.com/calendar/ical/en.indian%23holiday%40group.v.calendar.google.com/public/basic.ics
https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
