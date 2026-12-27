---
name: in-elec-meter-reading
description: Read a meter photo and submit a self meter reading where your discom allows it (meter reading bhejna, self reading, meter ki photo)
homepage: https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview
metadata:
  {
    "openclaw": { "emoji": "📷", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview",
        "checked": "2026-12-19",
      },
  }
---

# Submit self meter reading

## When to use

- "Meter reading bhejna hai"
- "Meter ki photo se reading nikalo"

## What you need

A clear photo of the meter display, and the discom. Self-reading works only for some discoms, for example BESCOM, MSEDCL or TPDDL apps.

## Steps

1. Read the digits from the photo. Say if the photo is blurry, ask for another, and say if a decimal digit is present.
2. Check it is not lower than the last reading on the bill.
3. Open the discom's self-reading page in the OpenClaw browser.
4. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat.
5. Enter the consumer number and the reading, and attach the photo if asked.
6. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: the reading you read from the photo. Then the submission result.

## Sources

https://www.npci.org.in/who-we-are/group-companies/npci-bharat-billpay-ltd/bharat-Connect-overview
