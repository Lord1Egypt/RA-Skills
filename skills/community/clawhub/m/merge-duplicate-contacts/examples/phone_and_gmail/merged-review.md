# Duplicate contacts: what changed

Read: gmail.csv (Google CSV, 4); phone.vcf (vCard, 4).
8 contacts in, 5 out: 3 duplicates merged into 3 contacts. Phone numbers without a country code were read as US.

## Merged

| # | Result | Merged from | Now has | Why | Check |
|---|---|---|---|---|---|
| 1 | Daniela Rivera | gmail.csv row 2; phone.vcf card 1 | 1 email, 1 phone | same email dani.rivera@example.com |  |
| 2 | Michael Nguyen | gmail.csv row 3; phone.vcf card 2 | 1 email, 1 phone | same phone +15550100157 |  |
| 3 | Ada Okoro | gmail.csv row 5; phone.vcf card 3 | 1 email, 1 phone | you chose to merge |  |

## Nothing lost

All 4 emails, 4 phones, 2 categories, 2 notes from the inputs are in the output.
