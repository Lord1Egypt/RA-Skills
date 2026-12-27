# Example: a deposit dispute, three emails

`mail.mbox.txt` is an invented mbox (the `.txt` ending only keeps the example uploadable; the skill reads it as an
mbox). It holds a landlord's email with a lease attached, the tenant's reply, and an HTML-only reply from the
landlord, each with Gmail labels.

    python scripts/email_export.py examples/deposit_dispute/mail.mbox.txt --out examples/deposit_dispute/output --threads --formats csv

`output/` holds the CSV and report. Without `--formats` it also writes the HTML, a PDF of the conversation and
the attachment (saved once, though it's attached twice). `--pdf-per-message` makes one PDF per email instead.
