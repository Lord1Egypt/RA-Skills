---
name: in-parent-doctor-appointment
description: Book a doctor visit, lab test with home sample or teleconsult for a parent in India (book appointment, Apollo, Practo, 1mg, blood test)
homepage: https://www.practo.com
metadata:
  {
    "openclaw": { "emoji": "🩺", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi", "ml", "te"],
        "users": ["elders", "nris", "parents"],
        "evidence": "https://www.legalserviceindia.com/Legal-Articles/are-you-struggling-with-nri-property-management-in-india/",
        "checked": "2026-12-19",
      },
  }
---

# Book doctor or lab test for parents

## When to use

- "Book blood test for my mother in Kochi"
- "Papa ke liye doctor appointment lagao"
- "Amma ke liye home sample collection book karo"

## What you need

Parent's name, city and area, the doctor or test, a date and time window, and the platform. The user logs in to their own account. Ask for the prescription if a test is needed.

## Steps

1. Ask the type: in-person visit, teleconsult, or lab test with home sample. Ask the city and preferred time.
2. Open the platform the user picks in the OpenClaw browser: https://www.apollo247.com, https://www.practo.com or https://www.1mg.com. Ask the user to log in.
3. Search the doctor or test, and read the options: doctor or lab name, fee, available slots, and address or home visit charge.
4. Show the two or three best options in a short table and let the user choose. Read the prescription if the user sends it, and match the test names exactly.
5. Fill the parent's details and slot only after the user confirms. Show every field and the amount before the final step.
6. If a captcha or OTP appears, ask the user to enter it. If the site is down or has changed, say so and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the parent's medical details, address or phone number after the booking.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://www.apollo247.com
https://www.practo.com
https://www.1mg.com
