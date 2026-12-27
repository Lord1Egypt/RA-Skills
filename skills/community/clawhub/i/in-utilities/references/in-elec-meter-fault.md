---
name: in-elec-meter-fault
description: Request a meter test when the meter runs fast or readings look wrong, and ask for a corrected bill (meter tez chal raha, meter test, wrong reading)
metadata:
  {
    "openclaw": { "emoji": "🔧", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://www.freepressjournal.in/bhopal/no-substance-in-547-cm-helpline-plaints-on-smart-meters-central-discom-over-smart-meter-complications-in-bhopal",
        "checked": "2026-12-19",
      },
  }
---

# Meter faulty or running fast

## When to use

- "Meter tez chal raha hai"
- "Meter test karwana hai"
- "My bill has an estimated reading, how do I get it corrected?"

## What you need

Recent bills, a photo of the meter display, and the discom. The test fee depends on the state supply code; check the discom page.

## Steps

1. Compare the last few bills' units with the meter display and the user's usage; point out jumps or estimated readings.
2. Open the discom's meter test or complaint page in the OpenClaw browser.
3. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat.
4. Fill: consumer number, meter number, complaint (fast meter or wrong reading), request for a meter test and a corrected bill. Read the test fee on the page; do not guess it.
5. Explain that the user can ask for an accuracy test; the rules are in the state supply code.
6. If the discom does not act, suggest `in-elec-cgrf-file`.
7. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: what the bills show. Then the request number and the next step.

## Sources

https://www.freepressjournal.in/bhopal/no-substance-in-547-cm-helpline-plaints-on-smart-meters-central-discom-over-smart-meter-complications-in-bhopal
