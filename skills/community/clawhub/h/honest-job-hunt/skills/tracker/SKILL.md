---
name: honest-job-hunt-tracker
description: |
  Track applications as local files: one tracker file, one
  folder per application, follow-up reminder dates, response
  rate stats, and follow-up email drafts the user sends. Use
  when an application is sent, when a reply arrives, or for a
  weekly review of the hunt.
license: MIT
metadata:
  version: "0.1.0"
---

# Tracker

Tracking is local files in the working folder. One tracker
file, one folder per application. No account, no hosted
board, no browser extension, no upload. The tracker answers
three questions at a glance: what is out, what is owed a
follow-up, and what is converting.

## Inputs

- The working folder, with one folder per application.
- The tracker file, from `templates/tracker.md`, or an
  existing one to update.
- Reply and outcome news, supplied by the user. The tracker
  never reads an inbox by itself.

## The tracker file

13 fields per row, modeled on the common spreadsheet shape
used by free trackers:

1. Company
2. Role and level
3. Source (where the posting was found)
4. Date applied
5. Status (saved, applied, screening, interview, offer,
   rejected, withdrawn, ghosted)
6. Resume version (folder name)
7. Cover letter sent (yes or no)
8. Contacts (recruiter or hiring manager, with role)
9. Last contact date
10. Next step
11. Follow-up due date
12. Response (none, reply, interview, offer, rejection)
13. Notes

Keep the tracker as Markdown or JSON, one row per
application. The template is Markdown. Either form is fine,
but pick one and keep it: two trackers diverge.

## Steps

### 1. Log every application

When an application is sent, add its row the same day, and
check that its folder holds the posting text, the resume
sent, the cover letter if one went, the audit report, and
the notes file. A row without a folder is a guess. A folder
without a row is invisible.

### 2. Follow-up dates

Compute the follow-up due date from the last-contact date:

- No reply after applying: follow up 7 days after the
  application date.
- After an interview: thank-you note the same day, then
  follow up 7 days after the last contact if silence.
- After a recruiter reply: follow up on the date promised
  in the reply, or 5 working days after, whichever the
  reply supports.

Write the due date in the row and in the application
folder's notes file. When a follow-up is due, draft the
email from `templates/follow-up-email.md`, grounded in the
role, the company, the stage reached, and how long the
silence has lasted. Nothing about the user's experience is
invented in a follow-up. The user sends it.

### 3. Record outcomes honestly

When a reply arrives, update the row: status, response,
last contact date, next step. Rejections are recorded, not
deleted. A rejection with a reason is the most useful row
in the file: it feeds the next application's gap list.

Ghosted means: no reply 21 days after the last contact,
with a follow-up already sent. Mark it, do not chase it
further.

### 4. Weekly review and stats

Once a week, compute from the tracker file only:

- Applications sent, by week and total.
- Response rate: replies divided by applications sent.
- Interview rate: interviews divided by applications sent.
- Response rate by source: which sources convert.
- Open follow-ups due this week.
- Gaps named in rejections, counted, so the next
  application round can address the most common one.

Report the stats with their denominators. A rate without a
denominator is decoration. Never project a rate into a
promise. Stats describe the past. They do not predict the
next reply.

## Output

The updated tracker file and, for a review, a short stats
block with denominators. Nothing is sent anywhere. The
follow-up drafts wait for the user.
