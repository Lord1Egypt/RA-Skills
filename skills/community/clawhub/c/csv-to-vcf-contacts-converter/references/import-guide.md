# Getting contacts in and out of each app

Menus move; if a step doesn't match what the person sees, the app's help page for "import contacts" or "export
contacts" has the current wording.

## Saving a spreadsheet so it converts cleanly

- **Excel**: File -> Save As -> "CSV UTF-8 (Comma delimited)", or just give the .xlsx: the converter reads it
  directly. Before saving, format phone-number columns as Text (select the column -> Format Cells -> Text), or
  Excel drops leading zeros and turns long numbers into 4.47701E+11.
- **Google Sheets**: File -> Download -> Comma-separated values (.csv), or Microsoft Excel (.xlsx).
- **Numbers (Mac)**: File -> Export To -> CSV (Text Encoding: Unicode UTF-8).
- One contact per row, one header row on top. Several emails or phones in one cell can be separated by ";".

## Exporting contacts

| From | Steps | File |
|---|---|---|
| Google Contacts | contacts.google.com -> select contacts -> More actions -> Export -> Google CSV or vCard | .csv or .vcf |
| iCloud (iPhone) | icloud.com/contacts -> select all -> Export vCard | one .vcf |
| iPhone without iCloud | Contacts app -> Lists -> touch and hold a list -> Export (iOS 16 and later); one contact: Share Contact | .vcf |
| Mac Contacts | Select all -> File -> Export -> Export vCard | .vcf |
| Outlook (new) / Outlook.com | People -> Manage contacts -> Export contacts | .csv |
| Classic Outlook | File -> Open & Export -> Import/Export -> Export to a file -> Comma Separated Values | .csv |
| Android / Samsung | Contacts app -> Manage contacts (Fix & manage) -> Export -> to a .vcf file | .vcf |

## Importing the converted file

- **iPhone or iPad**: email or AirDrop the .vcf to the phone and open it, then "Add all N contacts". Or on a
  computer: icloud.com/contacts -> + -> Import Contact -> the .vcf (iCloud rejects a single contact over about
  256 KB, which only happens with very large photos: use `--no-photos`).
- **Mac**: double-click the .vcf, or Contacts -> File -> Import.
- **Google Contacts / Gmail**: contacts.google.com -> Import -> Select file -> the .vcf or Google CSV -> Import.
  Google lists imports of more than 3,000 contacts at once as a known problem and says to split them: use
  `--split 3000`. An account holds up to 25,000 contacts.
- **Android**: first get the .vcf onto the phone: email it to yourself and open the attachment, upload it to
  Google Drive and open it there, or copy it over a USB cable into Downloads. Then tap it (or Contacts app ->
  Manage contacts -> Import -> .vcf file) and choose where to save: pick the Google account, so the contacts also
  sync to Gmail and to a new phone. Numbers come in labelled the way the file says; unlabelled numbers show as
  "Phone" or "Other", which is why mobile columns are worth mapping as mobile.
- **Outlook (new) / Outlook.com**: People -> Manage contacts -> Import contacts -> the Outlook CSV.
- **Classic Outlook**: File -> Open & Export -> Import/Export -> Import from another program or file -> Comma
  Separated Values -> the Outlook CSV -> pick the Contacts folder.

Importing adds contacts; it never replaces existing ones. If the same people are already in the app, import into
an empty list first or clean duplicates with the Merge Duplicate Contacts skill.

## Which vCard version

| Version | Who wants it |
|---|---|
| 3.0 | The safe default: iPhone, iCloud, Mac, Android, Google, Outlook |
| 4.0 | Newer apps and CardDAV servers that ask for it (RFC 6350) |
| 2.1 | Older phones, car kits and feature phones; text with accents is sent as UTF-8 quoted-printable |
