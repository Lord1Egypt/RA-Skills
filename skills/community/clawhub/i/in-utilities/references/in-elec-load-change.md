---
name: in-elec-load-change
description: Explain sanctioned load, the penalty for excess load and apply to increase or reduce it (load badhana, load extension, AC lagwaya, sanctioned load)
homepage: https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
metadata:
  {
    "openclaw": { "emoji": "📈", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Load enhancement or reduction

## When to use

- "Load badhana hai"
- "AC lagwaya, load kitna chahiye?"

## What you need

Appliance list with watts, the sanctioned load on the bill, the discom and state.

## Steps

1. Add up the appliances' watts (kW = watts / 1000). Allow for not everything running together and say it is an estimate.
2. Compare with sanctioned load on the bill. Excess-load penalty rules are in the state supply code; say to check them.
3. Open the discom's service request page for load enhancement or reduction in the OpenClaw browser.
4. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat.
5. Fill: consumer number, present load, requested load, reason; attach what the page asks (such as ID and a wiring test report). Read the fee shown; do not guess it.
6. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: estimated load needed against the sanctioned load. Then the request status.

## Sources

https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
