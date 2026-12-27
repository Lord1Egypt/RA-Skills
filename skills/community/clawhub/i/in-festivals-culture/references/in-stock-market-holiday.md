---
name: in-stock-market-holiday
description: Say whether NSE or BSE is closed on a festival day and when the Diwali muhurat session runs (NSE holiday list, market holiday, muhurat trading).
homepage: https://www.nseindia.com/resources/exchange-communication-holidays
metadata:
  {
    "openclaw": { "emoji": "📈", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "festivals-culture",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["investors", "salaried", "traders"],
        "evidence": "https://www.staffnews.in/2026/07/list-of-holidays-for-the-year-2027-gazetted.html",
        "checked": "2026-12-19",
      },
  }
---

# Stock market holiday for festivals

## When to use

- "Diwali pe market band hai kya"
- "NSE holidays 2027"
- "Is the market open on Holi?"

## What you need

The date or festival and the segment (equity, derivatives, commodity) if the user trades one.
No login is needed.

## Steps

1. Open https://www.nseindia.com/resources/exchange-communication-holidays in the OpenClaw browser. It may redirect to nseindia.in; that is fine.
2. Read the holiday table: date, day and description. Check the user's date against it and note the segment if the page splits them.
3. For muhurat trading, look for a circular on the same page or on the exchange's circulars. Read the session timing only from it. If it is not published yet, say so and tell the user to check the page near Diwali.
4. Do not use the page's JSON endpoint; it needs browser-like headers and is not a supported API.
5. If the page is down, blocked or shows a captcha, ask the user to open it and send a screenshot. Do not guess dates.
6. Remember that weekend dates are market-closed anyway, and exchange holidays differ from the government holiday list in the DoPT order.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not ask for or keep the user's demat account, broker login or holdings.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: "Open" or "Closed" for the date, with the holiday name. Then the muhurat timing if published, and the page to check.

## Sources

https://www.nseindia.com/resources/exchange-communication-holidays
https://www.staffnews.in/2026/07/list-of-holidays-for-the-year-2027-gazetted.html
