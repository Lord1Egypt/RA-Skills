# Worked example: data-handling note

Tables: customers (40 rows), accounts, cards, transactions, support_tickets (synthetic data with planted personal data).

| Table.column | Found | Done |
|---|---|---|
| customers.customer_id, accounts.customer_id, support_tickets.customer_id | join key | pseudonymised in one domain (format `CUST-######` kept) |
| accounts.account_id, cards.account_id, transactions.account_id | join key | pseudonymised in one domain |
| customers.first_name / last_name | names | replaced from a neutral list (never a real name in the data) |
| customers.email | email | `user…@example.com` |
| customers.phone | phone | reserved ranges (`07700 900xxx`, `555-01xx`) |
| customers.gov_id | SSNs and NI numbers | `9xx-xx-xxxx` / `QQ…C` |
| customers.date_of_birth | birth date (quasi) | year only |
| customers.address_line1 | street address | fake address |
| customers.postcode | postcode (quasi) | ZIP3 / UK outward code |
| accounts.account_number | IBANs and account numbers | same format, valid check digits for IBANs |
| cards.card_number | card numbers | `400000…` test numbers, valid Luhn |
| support_tickets.notes | names, emails, phones, card numbers, addresses inside text | scrubbed with the same pseudonyms |
| gender, country, segment, credit score, amounts, dates of transactions | not identifying on their own | kept |

Risk report: **PASSED**. No original personal value found anywhere in the output; all six joins match exactly as
before; row counts unchanged; kept columns identical. Quasi-identifiers (birth year, postcode area, gender): rows
unique before and after are reported in `risk.json`; with 40 people most combinations stay unique, so treat the
output as pseudonymised test data, not anonymous data.

Key: held outside the output folder by the data owner. With it the pseudonyms can be recomputed; delete it if the
copy must never be linked back. Not covered: partial card numbers ("card ending 1234") in notes, data outside these
five files.
