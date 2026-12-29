# Getting email out of each service

## Gmail (Google Takeout)

1. Go to takeout.google.com, choose Deselect all, then tick Mail.
2. Optional: "All Mail data included" lets you pick labels, which keeps the download small.
3. Next step, choose .zip and a size, Create export. Google emails a link when it's ready (minutes to days).
4. The zip holds `Takeout/Mail/All mail Including Spam and Trash.mbox`. Give the skill the zip or the .mbox.

Gmail labels are kept in each email's `X-Gmail-Labels` header, so `--label` works. Each email appears once with all
its labels; if you combine overlapping exports, the skill drops repeats by Message-ID (or, for emails without one,
by date, sender, subject and text). The Takeout file includes Spam and Trash; the skill leaves those out unless you
add `--include-spam-trash`, and the report says how many it left out.

## Outlook (desktop, Windows or Mac)

- A few emails: select them, File, Save As (Windows) or drag to a folder (Mac). Choose `.eml` where offered; `.msg`
  files need another step (forward them to yourself from Outlook on the web, or use Thunderbird below).
- A whole mailbox: Outlook exports `.pst`, which this skill can't read. Install Thunderbird, add the same account
  (IMAP), let it download, then use the ImportExportTools NG add-on to export the folder as mbox or `.eml` files.

## Outlook.com, Hotmail, Microsoft 365 on the web

Open an email, the three dots, Download (saves `.eml`). For many emails, add the account to Thunderbird as above.

## Apple Mail (Mac)

Select a mailbox in the sidebar, Mailbox menu, Export Mailbox. It makes a `.mbox` folder; give the skill the
`mbox` file inside it (or the folder).

## Thunderbird

The ImportExportTools NG add-on exports any folder as mbox, `.eml` files or a zip of them. Thunderbird's own profile
folder also stores each mail folder as an mbox file without an extension; the skill reads those too.

## Yahoo, iCloud, Proton, others

Add the account to Thunderbird with IMAP (Proton needs its Bridge app), download, export as above. Yahoo's own data
download is a privacy archive, not a mailbox, and may not contain the emails' full text.

## Size and time

A large Gmail account can be several gigabytes. The skill streams the mbox, but PDFs of tens of thousands of emails
are slow and huge: filter first (sender, dates, label, search).
