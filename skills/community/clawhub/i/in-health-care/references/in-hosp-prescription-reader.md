---
name: in-hosp-prescription-reader
description: Read a photo of a doctor's handwritten prescription and list each medicine with dose and timing, flagging what is unclear (prescription, handwriting, dawai).
homepage: https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
metadata:
  {
    "openclaw": { "emoji": "📝" },
    "india":
      {
        "area": "health-care",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "low-literacy users"],
        "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
        "checked": "2026-12-19",
      },
  }
---

# Read handwritten prescription

## When to use

- "ye dawai kab leni hai"
- "Can you read this prescription photo?"
- "Doctor ki likhi parchi padh do"

## What you need

A clear photo of the prescription, flat and well lit. If it is blurred, ask for another.

## Steps

1. Read the photo and list each line: medicine name, strength, dose, times a day, days, and notes such as 'after food'.
2. Write medicine names only as legible. For any word that could be read two ways, write 'unclear' and show both guesses so the pharmacist can check; do not choose one.
3. Translate shorthand only when standard and clear: OD once a day, BD twice a day, TDS three times a day, HS at bedtime, SOS when needed.
4. Tell the user to confirm the final list with the doctor or the pharmacist before taking any medicine.
5. Offer reminders through `in-hosp-med-reminder` after the user confirms the list.

## Privacy

Do not keep the patient's name, age or phone number from the prescription after the reply.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

One line per medicine with timing, unclear items marked, and a note to confirm with the pharmacist.

## Sources

https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
