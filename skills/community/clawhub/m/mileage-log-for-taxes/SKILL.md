---
name: mileage-log-for-taxes
description: Build an IRS or HMRC mileage log from Google Maps Timeline, GPX tracks, a work calendar or a CSV. Sorts business, commute and personal trips and works out the claim at the current rates.
summary: "Mileage log for taxes: rebuild a trip-by-trip log from Google Maps Timeline, GPX and your work calendar, sort business from commuting, and work out the IRS or HMRC mileage claim."
version: "1.0.1"
license: MIT
tags: ["tax", "small-business", "finance", "accounting", "personal", "data"]
keywords: ["mileage log", "irs mileage rate", "hmrc mileage", "google timeline mileage", "mileage tracker", "business mileage", "schedule c mileage", "mileage allowance relief", "self employed mileage", "trip log"]
use_cases:
  - "Make an IRS mileage log from my Google Maps Timeline"
  - "Work out my business mileage claim for the tax year"
  - "Rebuild a mileage log I forgot to keep, using my calendar"
  - "Claim HMRC mileage at 45p and 25p for my self assessment"
  - "Separate business trips from commuting in my driving history"
---

# Mileage log for taxes

Turns where someone actually drove (Google Maps Timeline, GPS tracks) and why (their work calendar, client names)
into a trip-by-trip mileage log, then works out the claim: the IRS standard mileage rate in the US, or HMRC's
approved mileage rates in the UK. Runs offline with the standard library; nothing is uploaded.

- **Reads**: Google Maps Timeline in all three formats (the on-device export from Android or iPhone, Takeout's
  monthly Semantic Location History files, and raw `Records.json`), `.gpx` and `.tcx` tracks, `.ics` calendars
  (repeating events expanded, cancelled ones dropped, Outlook time zone names understood), and a CSV log
  (`date, from, to, miles|km, purpose, category`; its own `mileage-log.csv` reads back in).
- **Sorts** each driving trip into **business** (it arrives for, or leaves from, a calendar appointment; it goes to
  a named client or site; or the CSV says so), **commute** (home to the regular workplace, which isn't
  deductible), **personal**, or **review** (nothing matched: the person decides). Walking, transit, taxis and
  flights are left out; the same trip in two files (start and end within 2 minutes, distance within 5%, e.g. phone
  and dashcam) counts once. A trip that crosses midnight is dated by its start.
- **Rates**: IRS by trip date (2025: 70c; 2026: 72.5c to 30 June and 76c from 1 July). HMRC per tax year (6 April to
  5 April): 45p for the first 10,000 business miles and 25p after for cars and vans, 24p motorcycles, 20p bicycles.
- **Writes**: `mileage-log.csv` (date, times, from, to, miles, km, category, business purpose, rate, amount, why
  it got that category, source) and `mileage-report.md` (totals per tax year, trips needing a purpose, what to check).

Use it when a self-employed person, contractor, sales rep, landlord, delivery driver or employee needs a mileage
log for a tax return, Schedule C, a Self Assessment, a mileage allowance claim or an expense report, especially
when they didn't keep one and need to rebuild it.

## Steps

1. **Ask which country** (US or UK) and which **tax year**; ask for **vehicle** type in the UK.
2. **Get the trips.** Google Maps Timeline is the usual source (`references/getting-your-trips.md`: export from the
   phone's Maps settings; Takeout only has old data). GPS tracks or a CSV of odometer trips work too.
3. **Get the reasons.** A work calendar exported as `.ics` gives business purposes automatically. Clients and sites
   go in `--business-place`: a name as Takeout shows it, or `lat,lon` for on-device exports (which have no place
   names; matched within 300 m), optionally labelled: `"Client X=39.97,-82.90"` makes the purpose "Visit: Client X". If Timeline doesn't label home and work, ask for
   approximate coordinates (`--home lat,lon --work lat,lon`) so commutes are caught.
4. **Run it.**
   `python scripts/mileage_log.py Timeline.json --country us --calendar work.ics --business-place "Rivera Builders" --from 2026-01-01 --to 2026-12-31 --out mileage`
   Add `--tz America/Chicago` (where they drove) as a rule: Takeout, GPX and many calendar times are UTC only, and
   without it they're shown in this computer's zone (an unknown calendar zone falls back to `--tz`, with a warning).
5. **Go through the review rows with them.** Every business trip needs a purpose; ask about trips marked review in
   batches (by place), update the CSV's `category` and `business_purpose`, and rerun with the CSV as input if they
   want the totals recalculated. Each row's amount is worked from the miles shown, so the column adds up to the report.
6. **Hand over** the CSV and report. Point out the totals per tax year, and what's still missing.

## Rules

- This is a calculation aid, not tax advice. The person decides what was business; never mark a trip business
  without a calendar entry, a named place or their say-so.
- Commuting between home and a regular workplace is personal for both the IRS and HMRC, even on a day with a meeting.
- Keep the IRS record-keeping point in view: a log should be made at or near the time. A rebuilt log is stronger
  with the calendar and Timeline kept alongside it.
- Check `references/rates.md` dates: for a trip after the last rate on file, the report says to check irs.gov or
  gov.uk before filing.

## Files

- `scripts/trip_sources.py`: readers for Timeline (three formats), GPX/TCX and CSV logs.
- `scripts/ics_events.py`: the calendar reader (repeats, cancellations, Windows zone names).
- `scripts/mileage_log.py`: classification, IRS and HMRC rates, the log and the report.
- `references/rates.md`: rates with their dates and official sources; what counts as business travel.
- `references/getting-your-trips.md`: exporting Timeline on Android and iPhone, Takeout, and calendars.
- `examples/consultant_week/`: an invented Timeline export, calendar and the resulting log.

## Works well with

Other skills by the same author, on Agensi:
- **Schedule to Calendar: PDF, Photo or Spreadsheet to ICS**: turn a printed job list into the calendar this reads.
- **GPX, FIT and TCX Converter: Merge, Split and Fix Workouts**: convert FIT files or merge split tracks first.
- **Making Tax Digital Quarterly Prep: Sole Traders, Landlords**: for the rest of a UK sole trader's figures.
