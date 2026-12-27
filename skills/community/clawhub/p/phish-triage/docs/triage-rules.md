# Triage rules — every check, weight and edge case

Score: strong 3, medium 2, weak 1. PHISHING at 6 or more,
SUSPICIOUS at 3 to 5, SAFE at 0 to 2. Weights are fixed in
`scripts/phish_triage.py`; change a weight only with a reason
recorded here and fixtures re-run.

## Header checks

### auth_fail — 3
`Authentication-Results` contains `spf=fail`, `dkim=fail` or
`dmarc=fail`. A forged sender is the strongest single header
signal. If the header is missing entirely, no points are given
and the verdict lists "could not check" instead. Absence is not
a pass: many legitimate forwards strip the header, and a .txt
copy of a mail has no headers at all.

### auth_pass — 0
`spf=pass`, `dkim=pass` or `dmarc=pass` with no failure. Listed
as evidence with weight 0. It reassures, it never cancels other
signals: a phish can pass authentication when it comes from a
compromised real account.

### reply_to_mismatch — 2
Reply-To domain differs from the From domain (registrable
domains compared). Bulk senders and support desks do this
legitimately, which is why it is medium, not strong.

### return_path_mismatch — 2
Return-Path domain differs from the From domain. Same reasoning
as Reply-To: common in legitimate bulk mail, suspicious combined
with anything else.

## Sender identity checks

### display_name_spoof — 3
The From display name contains a known brand name
(`config/known-brands.json`) while the sender domain is not one
of that brand's official domains and is not on the allowlist.
Example: "PayPal Support" <security@paypa1-support.com>.

### lookalike_domain — 3
The sender host imitates a brand's official domain. Checked on
the full host, label by label, with hyphen parts also checked:
- the brand name as a subdomain of an unrelated domain
  (paypal.com.evil.example)
- the brand name inside a longer label (paypal-support,
  paypalsecure)
- a label within edit distance 2 of the brand name
  (paypa1, micros0ft)
A subdomain of the brand's own domain (mail.paypal.com) is not
flagged: the registrable domain is checked against the official
list first. A domain on the allowlist is never flagged.

### free_mail_brand_claim — 3
Sender domain is a free mailbox (gmail.com, outlook.com,
yahoo.com and the rest in the config) while the display name
claims a known brand. A real brand does not mail customers from
a free mailbox.

## Link checks

Links come from HTML anchors (visible text plus href) and from
bare URLs in the plain text. The script never fetches them.

### link_text_mismatch — 3
The visible text is a URL (or a bare domain) for one domain
while the href goes to another. The classic masked link.

### credentials_in_url — 3
A username or password sits before the @ sign in a link
(http://user:pass@evil.example/x).

### punycode_domain — 2
The link host contains `xn--`. Homograph attacks hide behind
punycode.

### ip_literal_url — 2
The link points at a raw IP address instead of a domain.

### url_shortener — 1
The link host is a known shortener (bit.ly, tinyurl.com, t.co
and the rest in the config). The real destination is hidden,
which is suspicious, but shorteners are also used legitimately.
Weak only.

### suspicious_tld — 1
The link TLD is on the config list (.zip, .mov, .tk, .ml, .ga,
.cf, .gq, .xyz, .top). Weak only: a TLD alone proves nothing.

## Attachment checks

Attachments are listed by filename only. They are never opened,
never decoded, never executed.

### dangerous_attachment — 3
Extension is executable-type: exe, scr, bat, cmd, js, jse, vbs,
vbe, ps1, msi, iso, img, dmg, com, pif, hta, jar, apk.

### archive_attachment — 1
Extension is zip, rar, 7z, tar or gz. Open only if expected.

## Language checks

The body (plain text plus HTML) is lowercased and matched on
fixed phrases. No language model is involved.

### credential_harvest — 2
A credential phrase is present AND the mail has a link:
"verify your account", "confirm your password", "update your
login", "sign in to verify", "password expired", "password will
expire", "unusual sign-in", "unusual login", "confirm your
identity", "validate your account", "account verification
required", "your account has been locked". Without a link the
phrase alone scores nothing.

### payment_redirect — 2
A payment-change phrase is present: "update bank details",
"new bank details", "new payment instructions", "change of bank
account", "updated bank account", "new account details for
payment", "wire the outstanding", "remit payment to". This is
the BEC shape, which usually has no link and no attachment, so
no link is required.

### urgency_pressure — 1
"urgent", "act now", "immediately", "within 24 hours",
"account will be closed", "account will be suspended",
"final notice", "last warning". Weak only. Real suppliers send
urgent mail too.

### generic_greeting — 1
"dear customer", "dear user", "dear valued customer",
"dear sir/madam", "hello customer" — but only when the display
name claims a known brand. A generic greeting in ordinary mail
scores nothing.

## Known approximations

- Registrable domain is the last two labels. Multi-part public
  suffixes such as co.uk are approximate: a lookalike on a co.uk
  domain may be missed or, rarely, misread. Documented here so a
  future version can use a public-suffix list without changing
  the verdict contract.
- The brand list is only what the owner configures. Unknown
  brands cannot be lookalike-checked.
- The script reads a saved copy. A .txt copy has no headers, so
  the authentication and Reply-To checks report "could not check".
