---
name: in-esanjeevani-prescription-explain
description: Read an eSanjeevani e-prescription and explain in plain words what each medicine is for and when it is written to be taken (eSanjeevani, prescription, dawai).
homepage: https://esanjeevani.mohfw.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💊" },
    "india":
      {
        "area": "health-care",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "low-literacy users", "rural"],
        "evidence": "https://newsonair.gov.in/esanjeevani-achieves-milestone-of-50-cr-teleconsultations-from-across-the-country/",
        "checked": "2026-12-19",
      },
  }
---

# Explain eSanjeevani prescription

## When to use

- "doctor ne jo dawai likhi uska matlab batao"
- "What does this eSanjeevani prescription say?"
- The user forwards an e-prescription PDF or photo from eSanjeevani.

## What you need

The e-prescription as a PDF, screenshot or photo. If it is blurred or cut off, ask for a clearer one.

## Steps

1. Read the document and list: doctor name, date, diagnosis or complaint if written, and each medicine with its strength, dose, how many times a day, how many days, and any note such as 'after food'.
2. Write the timing exactly as the prescription states. If a word or dose is unclear, mark it 'unclear' and ask the user to check with the doctor or pharmacist; never guess.
3. Say what the medicine is commonly used for only if the prescription or its name makes it clear, and add that the doctor's instructions decide how to take it.
4. List any follow-up date, test or advice the document gives.
5. Offer to set reminders using `in-hosp-med-reminder`; create nothing until the user says yes.
6. For side effects, extra symptoms or changing a dose, tell the user to call the doctor or visit a health centre.

## Privacy

Do not keep the patient's name, mobile number or health ID after the reply.
Keep medicine details only if the user agrees to reminders.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

One line per medicine: name, dose, times a day, days. Then follow-up and the next action. Use Hindi or the user's language.

## Sources

https://esanjeevani.mohfw.gov.in/
https://newsonair.gov.in/esanjeevani-achieves-milestone-of-50-cr-teleconsultations-from-across-the-country/
