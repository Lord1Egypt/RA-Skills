# Example: a florist's phone and Gmail contacts

A small business owner has contacts on an Android phone (`phone.vcf`, vCard 2.1) and in Gmail (`gmail.csv`,
Google CSV export). US numbers, so `--country US`.

`phone.vcf` (save this text as `phone.vcf` to run the example yourself):

```
BEGIN:VCARD
VERSION:2.1
N:Rivera;Dani;;;
FN:Dani Rivera
TEL;CELL:(555) 010-0142
EMAIL;HOME:dani.rivera@example.com
END:VCARD
BEGIN:VCARD
VERSION:2.1
N:Nguyen;Mike;;;
FN:Mike Nguyen
TEL;CELL:555-010-0157
NOTE:Delivers on Tuesdays
END:VCARD
BEGIN:VCARD
VERSION:2.1
N:Okoro;Ada;;;
FN:Ada Okoro
TEL;HOME:(555) 010-0163
END:VCARD
BEGIN:VCARD
VERSION:2.1
N:Okoro;Chidi;;;
FN:Chidi Okoro
TEL;HOME:(555) 010-0163
TEL;CELL:(555) 010-0164
END:VCARD
```

## First run

```bash
python3 scripts/dedupe_contacts.py gmail.csv phone.vcf --country US --out merged.vcf
```

8 contacts in. Merged automatically: Daniela / Dani Rivera (same email, Dani becomes the nickname) and
Michael / Mike Nguyen (same phone written two ways). Two pairs went to "To decide":

- Ada Okoro (Gmail) and Ada Okoro (phone): same name, nothing else in common.
- Ada Okoro and Chidi Okoro: different names sharing a home phone.

## Second run, after asking the owner

The owner said the two Ada Okoros are one person and Ada and Chidi are two people sharing a landline, so
`decisions.json` has `merge` and `keep_apart`:

```bash
python3 scripts/dedupe_contacts.py gmail.csv phone.vcf --country US --out merged.vcf --decisions decisions.json
python3 scripts/check_contacts.py merged.vcf --against gmail.csv phone.vcf
```

Result (`merged-review.md`): 5 contacts, nothing lost. The merged Daniela Rivera card in `merged.vcf`:

```
BEGIN:VCARD
VERSION:3.0
N:Rivera;Daniela;;;
FN:Daniela Rivera
NICKNAME:Dani
ORG:Rivera Events
EMAIL;TYPE=INTERNET,WORK,HOME:Dani.Rivera@example.com
TEL;TYPE=CELL:+1 555-010-0142
CATEGORIES:Clients
END:VCARD
```
