# Getting the file into a calendar

Give the person the steps for the app they use. Suggest importing into a new, separate calendar first: if
anything is wrong, they delete that one calendar instead of hunting down events.

## Google Calendar
1. On a computer, open calendar.google.com (the phone app can't import files).
2. Optional: next to "Other calendars", choose + then Create new calendar, and name it.
3. Settings (gear icon) then Settings, then Import & export.
4. Select the `.ics` file (or the `-google.csv`), pick the calendar to add it to, then Import.
Events then appear on every phone signed in to that Google account.

## Apple Calendar
- Mac: double-click the `.ics` file, or File then Import, and choose the calendar.
- iPhone or iPad: open the `.ics` from Mail, Messages or Files, then tap Add All and choose the calendar.

## Outlook
- New Outlook and Outlook on the web: Calendar, then Add calendar, then Upload from file, choose the `.ics` and the calendar.
- Classic Outlook for Windows: File, then Open & Export, then Import/Export, then "Import an iCalendar (.ics) or vCalendar file".
- The `-outlook.csv` file works with "Import from another program or file" in classic Outlook.

## Other apps
Any app that reads iCalendar files (Thunderbird, Proton Calendar, Fastmail, Samsung Calendar via Google, most
booking and school apps) can open the `.ics` file.

## Updating later
An imported file is a copy: changes to the schedule don't flow through. When the schedule changes, rebuild the
file from the corrected events and import it again. Events keep the same IDs, so apps that match on ID update
them; if duplicates appear, delete the separate calendar and import the new file into a fresh one.

## Sharing
Send the `.ics` file to family, staff or team members by email or chat; each person imports it into their own
calendar. For a rota, `--split-by who` makes one file per person so everyone gets only their own shifts.
