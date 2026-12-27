---
name: in-health-plan-compare
description: Choose a health insurance cover: suggest cover amount, family floater vs individual, and waiting periods (mediclaim, health policy, family floater)
homepage: https://www.bimasugam.co.in
metadata:
  {
    "openclaw": {
      "emoji": "👨‍👩‍👧"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "families",
        "parents",
        "salaried"
      ],
      "evidence": "https://irdai.gov.in/annual-reports",
      "checked": "2026-12-19"
    }
  }
---

# Choose health insurance cover

## When to use

- "Family ke liye health insurance konsa lu?"
- "How much health cover do I need in a metro city?"
- "Floater lu ya alag alag policy?"

## What you need

The user's city, ages of everyone to be covered, any existing conditions, any employer cover, and budget.
Ask for brochures or quotes from insurers if they have them.

## Steps

1. Ask the above. If the user only gives a city and family size, ask the rest before suggesting anything.
2. Explain floater vs individual in plain words: one shared sum for the family, or separate sums for each person. Say a floater can run out if two people claim in a year.
3. Suggest a starting cover range based on city tier and family. Say it is a rule of thumb, not an official rule, and that hospital costs in the user's city are the guide.
4. Extract from brochures: sum insured, room rent limit, co-pay, sub-limits, waiting periods (initial, pre-existing, specific disease), restoration, claim-free bonus and network hospitals near the user.
5. Check that employer cover ends if the job ends; suggest a personal policy too.
6. Explain portability: a policy can be moved to another insurer at renewal. Give the IRDAI site for the rules.
7. Point the user to insurer brochures and https://www.bimasugam.co.in, which is planned as a health marketplace. Quote APIs are partner-only, so do not fetch quotes yourself.
8. Do not recommend a particular insurer. Show a table of the plans the user supplied, side by side.
9. After a plan is chosen, offer `in-explain-policy` to read the final wording.

## Privacy

Never store full Aadhaar, PAN, bank account, loan account, policy or card numbers in memory or files; show only the last four digits back.
Do not keep the document after answering unless the user asks.

## Reply

Answer in the user's language.
First line: the key fact (status, amount, deadline or verdict).
Then the details in a short list, then the next action.
If you are unsure of a fact, say so and link the official page.

## Sources

https://www.bimasugam.co.in
https://irdai.gov.in/annual-reports
