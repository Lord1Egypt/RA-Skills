---
name: in-payslip-check
description: Read a payslip photo or PDF and explain earnings, PF, ESI and why in-hand salary is lower (payslip samjhao, in-hand salary, CTC, deductions).
homepage: https://prsindia.org/billtrack/code-on-wages-central-rules-2026
metadata:
  {
    "openclaw": {
      "emoji": "🧾"
    },
    "india": {
      "area": "employment-labour",
      "access": "document",
      "languages": [
        "en",
        "hi"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://prsindia.org/billtrack/code-on-wages-central-rules-2026",
      "checked": "2026-12-19"
    }
  }
---

# Payslip checker

## When to use

- "payslip samjhao"
- "in-hand salary kam kyun aaya"
- "Check if PF is deducted correctly on this payslip"

## What you need

The payslip as a PDF, photo or pasted text. Offer letter or CTC breakup too if the user has it.

## Steps

1. Read the payslip: month, gross earnings by head (basic, HRA, allowances), and every deduction (PF, ESI, professional tax, TDS, other).
2. Compute total earnings minus total deductions and check it matches net pay. Flag any mismatch.
3. Compute basic as a share of gross. Say that low basic reduces PF and gratuity; the wage definition under the Code on Wages is on the linked PRS page.
4. Explain each deduction in one line. For PF, say the employee share shown and ask the user to compare with the passbook; offer `in-pf-contribution-check`.
5. Do not say a deduction is illegal. Say what looks unusual and who to ask: HR, the employer, or the labour office.

## Privacy

Do not keep PAN, UAN, employee ID, bank account numbers or salary figures after the answer. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Give net pay and why it differs from gross first, then each flagged item, then what to ask HR.

## Sources

https://prsindia.org/billtrack/code-on-wages-central-rules-2026
