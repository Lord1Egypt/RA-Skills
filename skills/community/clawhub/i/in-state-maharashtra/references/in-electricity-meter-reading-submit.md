---
name: in-electricity-meter-reading-submit
description: Submit the monthly self meter reading to Mahavitaran when the bill is on average (MSEDCL meter reading, average bill, reading kashi dyaychi)
homepage: https://wss.mahadiscom.in/wss
metadata:
  {
    "openclaw": { "emoji": "📟", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["households"],
        "evidence": "https://www.mahadiscom.in/msedcl_mobile_app/",
        "checked": "2026-12-19",
      },
  }
---

# Submit self meter reading

## When to use

- "average bill aalay, reading kashi dyaychi"
- The user sends a related document, photo or SMS and asks what to do next.

## What you need

The consumer number and a clear photo of the meter display showing the current reading.

## Steps

1. Read the meter number and reading from the photo. If the digits are unclear, ask for a new photo. Confirm with the user.
2. Open https://wss.mahadiscom.in/wss and log in with the consumer number; the user types any OTP or captcha. Find the meter reading submission option. If it is not there, say so and point to the mobile app page https://www.mahadiscom.in/msedcl_mobile_app/.
3. Enter the reading exactly as the form asks. If unsure about decimal digits, ask the user.
4. Show the consumer number and the reading to the user and ask for approval. After yes, submit and note any confirmation.
5. If the portal rejects the reading or is down, stop and send the user to the Mahavitaran office or app.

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
