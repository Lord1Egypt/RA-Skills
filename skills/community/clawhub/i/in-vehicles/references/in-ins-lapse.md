---
name: in-ins-lapse
description: Explain what happens when motor insurance has expired: break-in inspection, penalty risk and what to do next (insurance expire, lapsed policy).
metadata:
  {
    "openclaw": { "emoji": "⏳" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["owners"],
        "evidence": "https://www.livelaw.in/top-stories/supreme-court-motor-accident-claim-compensation-cases-50-percent-vehicles-in-india-not-insured-remedial-measures-to-be-suggested-308356",
        "checked": "2026-12-19",
      },
  }
---

# Expired policy options

## When to use

- "insurance expire ho gaya"
- ""Bike insurance expire ho gaya hai, kya karun?""

## What you need

The policy PDF or the expiry date, the vehicle type and whether the vehicle has been driven since expiry.

## Steps

1. Read the document or message the user sends; if it is unreadable, ask for a clearer photo or the PDF. Read the expiry date and compute how many days ago it lapsed.
2. Explain that driving without valid third-party insurance is an offence and can lead to a fine; tell the user to check the current fine with the traffic police or the RTO.
3. Explain a break-in: after a lapse, insurers may inspect the vehicle before issuing a new comprehensive policy, and may drop the no claim bonus. The insurer decides.
4. Tell the user to stop driving until a new policy is issued if third-party cover has lapsed, and to renew through `in-ins-renew`.
5. Say that claims for an accident during the lapse are normally not covered.

## Privacy

Do not keep the policy number. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: lapsed or not, and since when. Then the options in order.

## Sources

https://www.livelaw.in/top-stories/supreme-court-motor-accident-claim-compensation-cases-50-percent-vehicles-in-india-not-insured-remedial-measures-to-be-suggested-308356
