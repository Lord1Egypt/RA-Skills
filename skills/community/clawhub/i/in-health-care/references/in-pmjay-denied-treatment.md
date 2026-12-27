---
name: in-pmjay-denied-treatment
description: Draft and file a PM-JAY complaint when a hospital refuses cashless Ayushman care or asks a deposit (CGRMS, 14555, Ayushman card refused, grievance).
homepage: https://cgrms.pmjay.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🏥", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["caregivers", "poor families", "rural"],
        "evidence": "https://eparlib.sansad.in/bitstream/123456789/3020886/1/AU1322_Vhdzcr.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Hospital refused Ayushman card

## When to use

- "hospital Ayushman card se ilaj nahi kar raha"
- "hospital asking deposit for Ayushman patient"
- "Hospital refused cashless treatment on my Ayushman card, how do I complain?"

## What you need

Patient name, Ayushman card or ID number, hospital name and city, date, who refused and what they said.
Any photo of a bill, deposit slip or refusal note.
The user's own login if the grievance form asks for one.

## Steps

1. If the patient needs urgent care now, tell the user to ask for the hospital's Ayushman help desk first and to call the helpline 14555 from their phone.
2. Write a short complaint draft: patient, card number (last four digits only in chat), hospital, date, what was refused or charged, and the amount asked. Show it to the user.
3. Open the grievance site https://cgrms.pmjay.gov.in/GRMS/ (https://cgrms.pmjay.gov.in/ redirects there) in the OpenClaw browser.
4. Find the grievance registration form. Fill only the fields the user has confirmed, using the draft text for the description. Attach files only if the user sends them.
5. On a captcha or OTP, stop and let the user type it. If the site is down or the form has changed, give the draft and the helpline 14555 so the user can file by phone.
6. After filing, read back the grievance ID and say the user can track it with the status skill `in-pmjay-grievance-status`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first.
Lead with the next action: call 14555 or file the grievance.
Then give the draft complaint text.
After filing, give the grievance ID.

## Sources

https://cgrms.pmjay.gov.in/GRMS/
https://eparlib.sansad.in/bitstream/123456789/3020886/1/AU1322_Vhdzcr.pdf
