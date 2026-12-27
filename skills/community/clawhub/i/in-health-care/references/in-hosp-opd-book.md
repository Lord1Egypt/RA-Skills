---
name: in-hosp-opd-book
description: Book, cancel or reschedule a government hospital OPD appointment on the ORS portal after the user logs in (ORS, AIIMS OPD, token, appointment).
homepage: https://ors.gov.in/orsportal
metadata:
  {
    "openclaw": { "emoji": "🏨", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "urban", "workers"],
        "evidence": "https://ors.gov.in/orsportal",
        "checked": "2026-12-19",
      },
  }
---

# Book, cancel or reschedule govt hospital OPD slot

## When to use

- "AIIMS me appointment book karo"
- "Safdarjung OPD token"
- "Cancel my OPD appointment on ORS"

## What you need

The hospital name, department, preferred date, and the patient's name and mobile number. The user types the Aadhaar or mobile OTP. For cancel or reschedule, the appointment number.

## Steps

1. Open https://ors.gov.in/orsportal in the OpenClaw browser and use the patient login or registration.
2. Enter the identity detail the page asks for (Aadhaar or mobile) only as the user gives it; show only the last four digits back. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
3. Choose the hospital and department, then pick from the dates and slots the page shows. Say if no slot is open and offer the nearest other date.
4. Check the patient details, hospital, department, date and slot. Stop here and follow the Approval section before confirming.
5. To cancel or reschedule, open the user's appointments, select the one the user names, and use the cancel or reschedule option only where the hospital shows it. If the option is missing, say that this hospital does not allow it online.
6. After confirming, read back the appointment number, date and time, and what the page says to carry. Offer a reminder.
7. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Give hospital, department, date, time and appointment number first, then what to carry.

## Sources

https://ors.gov.in/orsportal
