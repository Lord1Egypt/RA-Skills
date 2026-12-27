---
name: in-5g-eligibility
description: Check whether your phone and plan support 5G in your area and how to switch it on (5G chalega, Jio True 5G, Airtel 5G Plus, VoNR).
homepage: https://www.jio.com/5g/
metadata:
  {
    "openclaw": { "emoji": "📶", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "students"],
        "evidence": "https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984",
        "checked": "2026-12-19",
      },
  }
---

# Check 5G eligibility

## When to use

- "mere phone me 5G chalega?"
- "5G kaise on karu"
- "Does my plan include 5G in my area?"

## What you need

The phone make and model, the operator (Jio or Airtel), the city or PIN code, and the current plan name.
Ask for any that are missing.

## Steps

1. Open the operator page in the OpenClaw browser: https://www.jio.com/5g/ for Jio or https://www.airtel.in/5g/ for Airtel.
2. Find the phone-compatibility and city-coverage sections. Search the user's phone model and city exactly as the page asks.
3. If the page asks for a captcha or OTP, stop and ask the user to enter it. If the page is down or changed, say so and send the user to the linked page.
4. Check the plan: read the plan screenshot or the operator app plan page for any 5G benefit and its terms. Do not guess at data limits.
5. Explain how to enable 5G on the phone: Settings, Mobile network or SIM, Preferred network type, pick 5G or 5G/4G/3G/2G auto. Menu names differ by phone brand, so tell the user to search "5G" in Settings if it is not there.
6. For slow speeds, point to the TRAI MySpeed page https://myspeed.trai.gov.in. There is no open coverage API, so coverage shown is the operator's claim.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep personal numbers, IDs or addresses from what the user sends. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: yes, no or unsure for phone, area and plan, with the reason. Then the settings steps. Say that coverage can differ street to street.

## Sources

https://www.jio.com/5g/
https://www.airtel.in/5g/
https://myspeed.trai.gov.in
