# Example: a shop's customer list onto an iPhone (invented)

A bakery in Leeds keeps its customers in a spreadsheet (`customers.csv`, saved from Excel): a "Customer"
column, a mobile and a landline, email, an address, a loyalty card number and notes. Excel has already dropped the
leading 0 from one mobile number, one row is a trade customer (a café), and one row is empty.

```bash
python3 scripts/convert_contacts.py examples/shop_to_iphone/customers.csv --to vcf --out contacts.vcf --country GB --phones international
```

`contacts-report.md` is the result: 4 contacts, nothing lost. The "Customer" column was read as the name and
"Landline" as a phone; "Loyalty card" has no contact field, so it went into each contact's notes. Every number is
now in +44 form (7700900301 became +447700900301), "Patel, Rohan" became Rohan Patel, and The Corner Café is
filed as a company rather than a person called "The Café". One of the cards in `contacts.vcf`:

```
BEGIN:VCARD
VERSION:3.0
PRODID:-//csv-to-vcf-contacts-converter//EN
N:Patel;Rohan;;;
FN:Rohan Patel
ORG:Patel Catering
EMAIL;TYPE=INTERNET:rohan@patelcatering.example
TEL;TYPE=CELL:+447700900302
TEL:+441134960302
NOTE:Weekly order Fridays\nLoyalty card: LC-2202
END:VCARD
```

To put them on the phone: email or AirDrop `contacts.vcf` to the iPhone, open it, and tap "Add all 4 contacts".
