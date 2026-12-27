---
name: in-bank-holiday-check
description: Tell whether banks are closed on a date in your state per the RBI holiday list (bank holiday, bank band, second Saturday).
homepage: https://www.rbi.org.in/Scripts/HolidayMatrixDisplay.aspx
metadata:
  {
    "openclaw": { "emoji": "🏦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "festivals-culture",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "salaried", "shopkeepers"],
        "evidence": "https://www.staffnews.in/2026/07/list-of-holidays-for-the-year-2027-gazetted.html",
        "checked": "2026-12-19",
      },
  }
---

# Is the bank closed on a date

## When to use

- "kal bank band hai kya"
- "bank holiday in Kerala this week"
- "is bank open on 2nd Saturday"

## What you need

The date or period and the user's state or city. If the state is missing, ask for it: holidays differ by state.

## Steps

1. Open https://www.rbi.org.in/Scripts/HolidayMatrixDisplay.aspx in the OpenClaw browser. It is an HTML page with no login and no API.
2. Find the month and the row for the date. Read which states or cities are marked for that holiday.
3. Check if the user's state or city is in that list. Also check the general rule: banks are closed on all Sundays and on the second and fourth Saturdays. Confirm this against the RBI page if it states it.
4. If the page does not load, shows a captcha or looks changed, tell the user to open the link themselves. Do not guess from memory.
5. Remind the user that online banking, UPI and ATMs usually keep working on bank holidays, but ask them to check their own bank for branch-only services.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Nothing personal is needed beyond the state. Do not keep it after the chat.

## Reply

Reply in the user's language. First line: "Banks are closed" or "Banks are open" in their state on that date, with the holiday name.
Then the nearest next holiday if useful.

## Sources

https://www.rbi.org.in/Scripts/HolidayMatrixDisplay.aspx
