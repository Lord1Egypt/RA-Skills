---
name: phish-triage
description: Triage one saved suspicious email into a plain-English verdict (SAFE / SUSPICIOUS / PHISHING) with evidence and a next step. Deterministic stdlib checks, offline, never fetches a link or opens an attachment. Free, local, no API key.
---

# phish-triage — Phishing Email Triage

Take one suspicious email you saved as a file, run deterministic
checks on it with Python stdlib only, and get a plain-English
verdict: SAFE / SUSPICIOUS / PHISHING, with the evidence behind it
and a next step. It reads only. It never fetches a link, never opens
an attachment, never sends anything, and needs no API key.

## What it does

1. **Parse** a saved .eml, .txt or .md copy: From, Reply-To,
   Return-Path, Subject, Authentication-Results, links (visible
   text and destination), attachments (names only).
2. **Score** fixed checks with fixed weights. Strong signals are
   worth 3, medium 2, weak 1. Score 6 or more is PHISHING, 3 to 5
   is SUSPICIOUS, 0 to 2 is SAFE. The same email always gets the
   same verdict, and the evidence list shows exactly why.
3. **Report** what it could not check next to the verdict: a copy
   with no Authentication-Results header, or no links in it, says
   so instead of pretending those checks passed.
4. **Advise** one next step in plain English: delete it, verify
   through a channel you already trust, or report it.

A SAFE verdict means "no phishing signals were found in the checks
run". It is not proof the mail is clean, and the report says so
every time.

## Commands

```bash
python3 scripts/phish_triage.py samples/phishing-credential-harvest.eml
python3 scripts/phish_triage.py samples/suspicious-lookalike-invoice.eml --json
python3 scripts/phish_triage.py suspicious.eml --brands config/known-brands.json
```

Input: a saved email file (.eml with headers is best; a .txt or .md
copy works but has no headers to check). Exit codes: 0 = verdict
produced, 1 = file or read error, 2 = usage error.

## How the verdict is decided

- **Authentication.** SPF, DKIM or DMARC failing in the
  Authentication-Results header is a strong signal. No header at
  all is not a pass: it is listed under "could not check".
- **Sender identity.** A display name claiming a known brand
  while the sender domain is not that brand's domain is a strong
  signal. A lookalike domain is too: one letter changed, the
  brand name inside a longer domain, or the brand name used as a
  subdomain of an unrelated domain. A subdomain of the brand's own
  domain (mail.paypal.com) is not flagged. A free mailbox claiming
  to be a brand is a strong signal on its own.
- **Reply-To and Return-Path.** Either one pointing at a different
  domain than the From address is a medium signal.
- **Links.** Visible link text pointing at one domain while the
  link actually goes to another is a strong signal. So are
  credentials hidden in a URL and links to raw IP addresses.
  Punycode hosts, URL shorteners and odd TLDs are weak signals:
  suspicious, never enough alone.
- **Attachments.** Executable-type files (.exe, .scr, .js, .vbs,
  .iso and similar) are a strong signal. Archives are a weak
  signal. Attachments are listed by name only and never opened.
- **Language.** Credential-harvest phrases ("verify your account",
  "password expired") count only when the mail also has a link.
  Payment-change phrases ("update bank details", "new payment
  instructions") catch the BEC shape, which often has no link at
  all. Urgency and generic greetings are weak signals, never
  enough on their own. See `docs/triage-rules.md`.

## Configure it for your business

Edit `config/known-brands.json`: the brands your business actually
deals with (banks, suppliers, tools), and `allowlist_domains` for
domains you trust even though they look odd (a bulk sender, a
rebranded supplier). Lookalike detection only works for brands
listed here. An unknown brand cannot be lookalike-checked; only
the generic signals apply. That is a stated limit, not a bug.

## Why this exists

Phishing was the most-reported crime type in the US in 2024:
193,407 complaints to the FBI's Internet Crime Complaint Center,
and business email compromise cost victims $2.77 billion the same
year. The mail that costs a small business money rarely looks like
a hack. It looks like a supplier changing bank details, or a
PayPal login page with one letter changed. The owner who gets that
mail needs a verdict in seconds, in plain English, with the reason
attached — not a SOC playbook and not a model guessing. That is
what this skill is.

It is not an inbox scanner, not a blocklist, not a reputation
service, and not a guarantee. It checks one saved email at a
time, offline, and tells you what it found and what it could not.

## Neighbours, stated honestly

The lane is not empty. `MuhammadMurtuzaHussain/phishing-triage-skill`
(0 stars) teaches an LLM agent to triage like a SOC analyst. On
Agensi, "Phishing & BEC Incident Commander" ($9, inside the $50
Cyber Defense Pack) is an incident-command playbook for SOC
teams, and "Inbox Triage" (free) flags phishing as one feature of
inbox-wide prioritising. `mlab-sh/mlab-claude` has a phishing-triage
skill that calls a paid API. This skill is different in one way:
deterministic stdlib checks, offline, no API key, one email, one
plain-English verdict, tested. See `research-notes.md`.

## Humanizer pass

Every English file in this skill got the team's humanizer pass:
plain words, no em/en dashes, no inflated claims, no "not X but Y"
framing. Facts were not changed.
