---
name: in-elec-outage-complaint
description: Register a no-supply or transformer complaint with your discom, get the complaint ID and escalate (light nahi aa rahi, transformer kharab, 1912)
homepage: https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
metadata:
  {
    "openclaw": { "emoji": "🚨", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "households", "rural"],
        "evidence": "https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Register power-cut complaint

## When to use

- "Light nahi aa rahi, complaint karni hai"
- "Transformer kharab hai"

## What you need

Consumer number, address or landmark, the time since supply stopped, and the discom.

## Steps

1. Check `in-elec-outage-check` first for a planned cut.
2. Open the discom portal or app complaint page in the OpenClaw browser.
3. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat.
4. Fill: consumer number, address, type (no supply or transformer fault), since when. Draft the text in chat for approval.
5. The user can also call the toll-free number: 1912 is the national consumer helpline, and some states use 19120. Check the number on the bill.
6. Give the complaint ID. If unfixed, escalate in order: discom, then CGRF (`in-elec-cgrf-file`), then Electricity Ombudsman (`in-elec-ombudsman`).
7. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: the complaint ID or that it is drafted. Then the escalation step.

## Sources

https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
