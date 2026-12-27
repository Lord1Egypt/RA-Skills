# How contacts are matched and merged

## When two contacts are merged automatically

| They share | And the names | Result |
|---|---|---|
| a personal email (not info@, sales@ ...) or a phone number | fit (see below) | merged |
| a personal email or phone | don't fit | To decide (a family landline, a shared work line) |
| a personal email or phone, one being a company card with no person's name | - | To decide (person vs company) |
| only a shared mailbox (info@, office@, sales@, support@, hello@, admin@ ...) | - | To decide |
| nothing, but the same full name and the same company | - | merged |
| nothing, but the same full name, and one of them has no email or phone at all | - | merged |
| nothing, but the same full name | - | To decide (two people with one name) |
| nothing, the same surname and a near-identical first name | - | To decide (a typo?) |

Names **fit** when one is blank; one contains the other ("John Smith" and "John A Smith"); they are nicknames of
the same name (Bob/Robert, Kate/Katherine, Sam/Samuel and about 40 more); one is an initial ("J Smith"); or the
first name is spelt nearly the same with the same surname ("Jonathan"/"Jonathon"). Accents, capitals, titles
(Dr, Mrs) and suffixes (Jr, PhD) are ignored when comparing. "Smith, John" is read as John Smith.

Emails match ignoring capitals. Phone numbers match after turning them into international form with the
`--country` given: `07700 900123` (GB) = `+44 7700 900123` = `0044 7700 900123`. Extensions ("x12", "ext. 12")
are ignored for matching. A chain counts: if A shares an email with B and B shares a phone with C, all three
become one.

## How a group is merged

- **Name**: the fullest form (most parts, then the longest, then the accented one: José Álvarez over Jose
  Alvarez, Katherine over Kate). Short forms of the same name go into the nickname. A genuinely different name
  is written into the note as "Also listed as: ...". Titles and suffixes are kept.
- **Emails, phones, websites**: every distinct one, with their labels combined (home, work, mobile). If one copy
  of a number has the +country form, that form is kept.
- **Addresses**: every distinct address; a less complete copy of the same address (no county, say) is dropped in
  favour of the complete one.
- **Company and job title**: the first one found; a different company is written into the note and flagged.
- **Birthday, anniversary**: the first one found; a different date is written into the note and flagged.
- **Notes**: all distinct notes, joined. Extra spreadsheet columns arrive here as "Column: value".
- **Labels / groups**: all of them. **Photo**: the largest.
- Anything else in a vCard (social profiles, custom fields, related people) is carried across unchanged.

Every email, phone, website, address, note and label from the inputs is checked to be in the output; the script
stops with an error if one is missing.

## decisions.json

Written next to the output when there is anything to decide:

```json
{"pairs": [
  {"a": "google.csv#4", "b": "iphone.vcf#2", "names": "Anna Lee / Ben Lee",
   "reason": "share phone +442079460103 but the names differ ...", "decision": "undecided"}
]}
```

Set `decision` to `merge` or `keep_apart` and run again with `--decisions decisions.json`. Pairs left
`undecided` stay apart and stay listed. You can also add your own:

```json
{"merge": [["google.csv#7", "outlook.csv#12"]], "keep_apart": [["google.csv#2", "iphone.vcf#5"]]}
```

IDs are the file name and the row (CSV, counting the header as row 1) or card number (vCard), as shown in the
review report. If two contacts marked keep_apart are still linked through a third, the script stops and names
them: mark that link keep_apart too.

## Output formats

- `.vcf` (vCard 3.0): imports into Google, iCloud, Mac, Android, Samsung and Outlook.com. Use this by default.
- `--csv google`: Google Contacts CSV, as many email/phone/address columns as needed.
- `--csv outlook`: Outlook CSV. Outlook has fixed columns (3 emails, one phone per type, 3 addresses);
  anything that doesn't fit goes into the contact's Notes and is listed in the review report.
