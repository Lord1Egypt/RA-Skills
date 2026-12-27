---
name: in-bhunaksha-map
description: View a plot map (Bhu Naksha) for a survey or khasra number and read area and neighbouring plots (bhunaksha, naksha, plot map, cadastral map).
homepage: https://bhunaksha.nic.in
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["buyers", "farmers"],
        "evidence": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412",
        "checked": "2026-12-19",
      },
  }
---

# View cadastral map (Bhu Naksha)

## When to use

- "Mere plot ka naksha dikhao"
- "Show the map of survey number 45 in my village"
- "Khasra 123 ke aas paas kiske plot hain?"

## What you need

State, district, tehsil or taluka, village, and the survey or khasra number. The user's login is needed only if the state variant asks for it.

## Steps

1. Open https://bhunaksha.nic.in and choose the state; the site lists the state variants it supports. If the user's state is not listed, say so and ask which state portal to use.
2. Select district, tehsil, village in order, then enter the survey or khasra number in the plot search.
3. Read the plot outline, the area shown, and the numbers of neighbouring plots on each side.
4. State plainly that the map is indicative and does not prove ownership; for owner details point to the land record skill `in-land-record-view`.
5. If a captcha or OTP appears, stop and ask the user to enter it. If the page is down or looks different from these steps, say so, give the link, and do not guess.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: plot number, village and area shown. Then the neighbouring plot numbers. End with the offer to fetch the land record.

## Sources

https://bhunaksha.nic.in
https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412
