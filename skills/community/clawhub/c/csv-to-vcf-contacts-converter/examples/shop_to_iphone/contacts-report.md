# Contacts converted

4 contacts from customers.csv to vCard 3.0: contacts.vcf.

- customers.csv: read as spreadsheet

## Columns

| File | Column | Read as |
|---|---|---|
| customers.csv | Customer | full name |
| customers.csv | Mobile | phone |
| customers.csv | Landline | phone |
| customers.csv | Email | email |
| customers.csv | Company | company |
| customers.csv | Address | street address |
| customers.csv | Town | city |
| customers.csv | Postcode | postcode |
| customers.csv | Birthday | birthday |
| customers.csv | Loyalty card | kept in Notes |
| customers.csv | Notes | notes |

## Check

Nothing lost: every name, email address and phone number in the input is in the output.
5 phone number(s) rewritten in international form (+...), reading numbers without a country code as GB.
First and last names were taken from the full name for 3 contact(s), so phones can sort them.
1 empty row(s) skipped: customers.csv row 5.

## To check

- Amira Haddad: '7700900301' looks like a number Excel stored without its leading 0; written as +447700900301
