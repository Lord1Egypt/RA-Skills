# The sending check

Asked once, beside the first drafts. An amber line for each "no", never a stop.

| Item | Rule | Why |
|---|---|---|
| Mailbox | A real person's mailbox on the work domain, not a free webmail | Free webmail gets about half the replies (one large vendor dataset) |
| SPF, DKIM, DMARC | All three set; DMARC at least `p=none` | Gmail and Yahoo require SPF or DKIM from every sender, all three near 5,000 a day; Outlook.com too since May 2025 |
| Volume | 20 to 50 a day per mailbox at most; a new mailbox starts with a handful and grows over weeks | Google: start low, increase slowly |
| Spam complaints | Under 0.1%, never 0.3% | Above 0.3% Gmail stops helping the sender |
| Bounces | Under 2%; a hard bounce is removed at once | A high rate reads as a bought or guessed list |
| Tracking | Off: no open pixel, no wrapped links | Open counts are unreliable, and tracking-off emails got more replies in one 31M-email vendor dataset |
| Format | Plain text; no image, attachment or link in email 1 | Reads as a person |
| Opt-out | A plain line in every email, honoured within 2 days | Yahoo: 2 days; US law: 10 business days at most |

To check SPF, DKIM and DMARC: the user sends themselves an email to a Gmail address, opens "Show original",
and each of the three says PASS. One that does not: the domain's admin adds the records their email
provider gives.

Not worth doing: warm-up networks (no independent proof; one large tool closed its own over Gmail's terms), avoiding "spam
words" (filters learn from complaints), a second lookalike domain.

A new list starts with one small batch whose bounces are read before the rest. People who never answered a
full sequence are not written to again for a few months.
