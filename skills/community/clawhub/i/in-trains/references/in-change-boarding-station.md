---
name: in-change-boarding-station
description: Change the boarding station of a booked IRCTC ticket, with limits and fee caveats (change boarding point, boarding station change)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🔄", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# Change boarding station

## When to use

- "boarding station badalna hai"
- "Change my boarding point to Kanpur"
- "Is station se nahi, aage wale station se chadhna hai"

## What you need

The PNR, the new boarding station, and the IRCTC login.

## Steps

1. Open https://www.irctc.co.in in the OpenClaw browser and ask the user to sign in. IRCTC has no public API for individuals, so use the OpenClaw browser, logged in as the user on their own machine.
2. Open booked ticket history, choose the ticket by PNR, and read the current boarding station and status.
3. Look for the Change Boarding Point option for that ticket. If the option is not there or is greyed out, tell the user that the change may not be allowed for this ticket now.
4. Select the new station from the route list. It must be a station on the train's route after the original one.
5. Read any warning on the page about limits, one change per ticket, or the original station fare being lost. Show it to the user word for word; do not state limits yourself. The rules are on the IRCTC and Indian Railways pages.
6. Stop before confirming. Show old and new boarding station and wait for the yes.
7. If a captcha or OTP appears, ask the user. If the page is down or changed, stop and suggest trying later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

First line: whether the change is allowed. Then old and new station and any warning from the page.

## Sources

https://www.irctc.co.in
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
