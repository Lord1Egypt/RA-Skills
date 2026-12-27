# Getting contacts out, and the clean list back in

Menus move around; if a step doesn't match what the person sees, the app's help page for "export contacts" or
"import contacts" has the current wording.

## Exporting

| App | Steps | File |
|---|---|---|
| Google Contacts (Gmail, Android phones signed in to Google) | On a computer, open contacts.google.com. Tick one contact, then Selection actions → All. More actions → Export → Google CSV (or vCard). | `contacts.csv` or `.vcf` |
| iCloud (iPhone, iPad, Mac) | On a computer, open icloud.com/contacts. In All Contacts, choose Select All Contacts from the menu, then Export vCard. | one `.vcf` with everyone |
| Mac Contacts app | Select all (Cmd+A), then File → Export → Export vCard. | `.vcf` |
| New Outlook / Outlook.com | People → Manage contacts → Export contacts → choose the folder → Export. | `.csv` in Downloads |
| Classic Outlook (Windows) | File → Open & Export → Import/Export → Export to a file → Comma Separated Values → Contacts. | `.csv` |
| Android without Google sync, Samsung | Contacts app → menu → Manage contacts (or Fix & manage) → Export → to a `.vcf` file. | `.vcf` |
| Mailing tools, CRMs, sign-up sheets | Their "export contacts / audience / customers" to CSV, or save the spreadsheet as CSV. | `.csv` |

Contacts that sync (a phone signed in to Google or iCloud) only need exporting once, from the website. Export
every place that holds its own copy.

## Putting the clean list back

Importing a file **adds** its contacts; it never removes the old ones. Cleaning an address book in place is
therefore: back up, remove the old contacts, import the merged file. Always in that order.

1. **Back up first.** Export everything again from the app being cleaned, and keep that file somewhere safe.
   Don't continue until the backup file exists and opens.
2. **Check the merged file**: `check_contacts.py merged.vcf --against <originals> --country XX` must print VALID
   and "Nothing lost".
3. **Remove the old contacts** in the app (select all, delete). Google Contacts and iCloud both keep deleted
   contacts recoverable for a while (Google: Trash; iCloud: Data Recovery on icloud.com), which is a second
   safety net, not a replacement for the backup.
4. **Import the merged file:**
   - Google Contacts: contacts.google.com → Import → Select file → `merged.vcf` (or `merged-google.csv`) →
     Import. Google may struggle with more than 3,000 contacts in one import: split larger lists.
   - iCloud: icloud.com/contacts → + → Import Contact → `merged.vcf`.
   - Mac Contacts: File → Import → `merged.vcf`.
   - New Outlook / Outlook.com: People → Manage contacts → Import contacts → `merged-outlook.csv`.
   - Classic Outlook: File → Open & Export → Import/Export → Import from another program or file → Comma
     Separated Values → `merged-outlook.csv`.
   - Android / Samsung: Contacts app → Manage contacts → Import → `merged.vcf`.
5. Spot-check a few merged people from the review report on the phone.

A gentler option for a nervous person: import the merged file into a new, empty account or a new contacts list
first, look through it, and only then replace the old contacts.

## When the contacts live in two places that sync with each other

If Google and iCloud (or Outlook) both sync to one phone, the duplicates often come from the phone showing both
accounts. Clean one account, then either stop syncing contacts from the other or remove its copies, otherwise
the duplicates come back on the next sync.
