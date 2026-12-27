---
name: in-electricity-outage-schedule
description: Check MSEDCL planned shutdown notices for an area (light kadhi jaanar, power cut, Mahavitaran shutdown, load shedding)
homepage: https://wss.mahadiscom.in/wss
metadata:
  {
    "openclaw": { "emoji": "🔌", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://www.mahadiscom.in/msedcl_mobile_app/",
        "checked": "2026-12-19",
      },
  }
---

# Planned shutdown schedule

## When to use

- "udya light kadhi jaanar"
- The user sends a related document, photo or SMS and asks what to do next.

## What you need

The consumer number or the area, town and feeder or transformer name if known.

## Steps

1. Open https://wss.mahadiscom.in/wss and look for planned shutdown or outage notices. If a login is needed, ask the user to log in with the consumer number.
2. Find notices for the user's area and read date, time window and reason.
3. If no notice is found, say none is shown and the cause may be a fault; point to the app page or the office.
4. Offer a reminder before the shutdown time. Create it only after a yes.
5. If the portal is down or the page has changed, give the link and say the schedule could not be checked.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep ID numbers, mobile numbers or consumer details beyond this task unless the user agrees.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Marathi, Hindi or English).
First line: the key fact (status, amount, due date or what is needed). Then the next action in short steps.

## Sources

https://wss.mahadiscom.in/wss
https://www.mahadiscom.in/msedcl_mobile_app/
