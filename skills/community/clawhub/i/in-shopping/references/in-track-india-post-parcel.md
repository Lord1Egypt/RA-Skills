---
name: in-track-india-post-parcel
description: Track a Speed Post, registered post or parcel by article number and explain each scan (India Post, Speed Post tracking, rakhi parcel, EE number).
homepage: https://www.indiapost.gov.in/vas/pages/trackconsignment.aspx
metadata:
  {
    "openclaw": { "emoji": "📬" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "rural", "small-sellers", "students"],
        "evidence": "https://www.indiapost.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Track an India Post parcel

## When to use

- "Speed post tracking EE123456789IN"
- "Meri rakhi ka parcel pahucha kya?"
- "Where is my registered post?"

## What you need

The article or consignment number (13 characters, such as EE123456789IN) or a screenshot or receipt showing it.
Ask for it if missing.

## Steps

1. Read the number from the text or the receipt photo and repeat it to the user to confirm.
2. Open the India Post tracking page https://www.indiapost.gov.in/vas/pages/trackconsignment.aspx. It has a captcha, so ask the user to type it, or ask the user to open the page and send you a screenshot of the result.
3. There is no open API. The page returned an error from the check environment on 2026-12-19, so its working was not verified; if it fails, say so and give the link.
4. Read the events list from newest to oldest: date, time, office, event. Explain terms plainly: booked, dispatched, received at a delivery office, out for delivery, delivered, item undelivered.
5. If the last event is "out for delivery" or "undelivered", say what that usually means and suggest contacting the delivery office named in the scan.
6. If the number is not found, it may be too new; suggest trying again later and checking for typing mistakes.
7. If the parcel looks lost, point to the India Post site https://www.indiapost.gov.in/ for its complaint options and do not quote timelines.

## Privacy

Do not keep the sender or receiver address or phone numbers. Keep the article number only if the user wants later checks.

## Reply

Answer in the user's language, simply, as for an elder.
First line: current status and where the parcel is.
Then the last two or three scans in plain words.
End with the next action.

## Sources

https://www.indiapost.gov.in/vas/pages/trackconsignment.aspx
https://www.indiapost.gov.in/
