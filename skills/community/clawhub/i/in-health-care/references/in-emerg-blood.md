---
name: in-emerg-blood
description: Find a nearby blood bank and blood stock by group through e-RaktKosh (B+ blood chahiye urgent, blood bank near me, e-RaktKosh)
homepage: https://www.eraktkosh.in/
metadata:
  {
    "openclaw": {
      "emoji": "🩸",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "health-care",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "families"
      ],
      "evidence": "https://www.eraktkosh.in/",
      "checked": "2026-12-19"
    }
  }
---

# Find a blood bank

## When to use

- "B+ blood chahiye urgent"
- "Blood bank near me with O negative"
- "Mere sheher me blood stock kahan hai"

## What you need

The blood group, city or district, and number of units.

## Steps

1. Open https://www.eraktkosh.in/ in the OpenClaw browser and use the blood stock search.
2. Enter state, district and blood group as the form asks.
3. If a captcha appears, ask the user to type it.
4. Read each blood bank: name, address, stock listed, and phone if shown.
5. Tell the user stock may be out of date and to phone the blood bank before going; also to ask the hospital about a replacement donor rule.
6. If nothing is found, try a nearby district and tell the user to ask the treating hospital's blood bank.
7. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the patient's name or the user's phone number after the answer.

## Reply

Answer in the user's language, short.
Give the nearest banks with stock first, then say to call before going.

## Sources

https://www.eraktkosh.in/
