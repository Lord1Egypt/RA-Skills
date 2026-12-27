---
name: in-upgrade-vikalp
description: Explain IRCTC Vikalp and set it so a waitlisted ticket can shift to another train (Vikalp, alternate train, WL, waitlist, IRCTC booking)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🔀", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students"],
        "evidence": "https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Set Vikalp on a train booking

## When to use

- "Vikalp kya hota hai, laga du?"
- "Can I let my waitlisted ticket move to another train?"
- "WL aaya to dusri train mein shift ho jaye, kaise karun?"

## What you need

- The journey: from station, to station, date and class.
- The user to be signed in to IRCTC in the OpenClaw browser, or willing to sign in themselves.
- If the user only asks what Vikalp is, no login is needed.

## Steps

1. Explain in two lines: Vikalp is an option offered during IRCTC booking.
   If the ticket stays waitlisted, IRCTC may move the passengers to another train on the same route.
   The user should read IRCTC's own Vikalp terms on the booking page before agreeing, because they can change.
2. Open https://www.irctc.co.in in the browser and let the user sign in.
   If a captcha or OTP appears, stop and ask the user to enter it.
3. Search the train and date, and go to the passenger details page.
4. Find the Vikalp or "Consider for alternate train" tick box on that page and read its note aloud to the user.
5. Tell the user plainly: a shifted ticket may be in a different train and time, and the original train choice is no longer guaranteed.
6. Tick or leave it unticked only as the user decides.
7. If the page has no such option, the layout changed or IRCTC is down, say so, do not guess the field, and ask the user to check the IRCTC site or app.
8. Stop at the payment step.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the IRCTC password, passenger ID numbers or phone numbers.
Keep only the train, date and route if the user agrees.

## Reply

Answer in the user's language.
First line: whether Vikalp is on or off for this booking.
Then one line on what it means and the next action.

## Sources

https://www.irctc.co.in
https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html
