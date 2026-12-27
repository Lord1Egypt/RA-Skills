# phish-triage

One suspicious email, one plain-English verdict: SAFE / SUSPICIOUS / PHISHING.

Save the mail as a file, run one command, and get the verdict with
the evidence behind it and a next step. Python stdlib only. No API
key, no network, no setup. It never fetches a link, never opens an
attachment, never sends anything.

## Quick start

```bash
python3 scripts/phish_triage.py samples/phishing-credential-harvest.eml
python3 scripts/phish_triage.py suspicious.eml --json
```

Exit codes: 0 = verdict produced, 1 = file or read error,
2 = usage error.

## How it decides

Fixed checks, fixed weights. Strong signals are worth 3, medium 2,
weak 1. Score 6 or more is PHISHING, 3 to 5 is SUSPICIOUS, 0 to 2
is SAFE. The same email always gets the same verdict.

| Check | Weight | What it catches |
| --- | --- | --- |
| SPF/DKIM/DMARC fail | 3 | forged sender |
| Display name claims a brand, domain is not the brand's | 3 | brand impersonation |
| Lookalike sender domain | 3 | paypa1, paypal-support, paypal.com.evil.example |
| Link text domain differs from link destination | 3 | masked links |
| Credentials hidden in a URL | 3 | user:pass@ links |
| Dangerous attachment (.exe, .scr, .js, .vbs, .iso...) | 3 | malware delivery |
| Free mailbox claiming to be a brand | 3 | gmail sender as "Apple Support" |
| Reply-To or Return-Path domain differs from From | 2 | reply hijack |
| Credential-harvest wording plus a link | 2 | "verify your account" |
| Payment-change wording | 2 | the BEC shape: "update bank details" |
| Punycode host, raw IP link | 2 | hidden destinations |
| URL shortener, odd TLD, urgency, generic greeting | 1 each | weak signals, never enough alone |

A SAFE verdict means "no phishing signals were found in the checks
run". It is not proof the mail is clean. What could not be checked
(no Authentication-Results header, no links in the copy) is printed
next to the verdict every time.

## Demo (fabricated samples, invented mail)

```
$ python3 scripts/phish_triage.py samples/phishing-credential-harvest.eml
Verdict: PHISHING (score 18)
  - [3] Authentication-Results shows failed checks: spf, dkim, dmarc
  - [3] display name claims PayPal but the sender domain is paypa1-support.com
  - [3] sender domain paypa1-support.com looks like an imitation of PayPal
  - [3] link shows https://www.paypal.com/signin but goes to paypa1-support.com
  - [2] mail asks you to verify or log in (verify your account) and includes a link
  - [2] Reply-To goes to paypa1-support.net but the mail claims to come from paypa1-support.com
  - [1] mail pushes urgency (within 24 hours)
  - [1] mail opens with a generic greeting (dear customer) while claiming to be PayPal

$ python3 scripts/phish_triage.py samples/suspicious-lookalike-invoice.eml
Verdict: SUSPICIOUS (score 5)
  - [2] Reply-To goes to northwind-pay.com but the mail claims to come from northwind-traders.com
  - [2] mail asks for a payment change (update bank details)
  - [1] mail pushes urgency (urgent)

$ python3 scripts/phish_triage.py samples/legitimate-order-confirmation.eml
Verdict: SAFE (score 0)
  - [0] Authentication-Results shows passed checks: spf, dkim, dmarc
```

## Configure it

Edit `config/known-brands.json` for the brands your business deals
with, and add trusted-but-odd domains to `allowlist_domains`.
Lookalike detection only works for brands listed there.

## Why this exists

Phishing was the most-reported crime type in the US in 2024:
193,407 complaints to the FBI's Internet Crime Complaint Center.
Business email compromise cost victims $2.77 billion the same
year. The mail that costs a small business money usually looks
like a supplier changing bank details, or a login page with one
letter changed. The owner needs a verdict in seconds, in plain
English, with the reason attached.

## Neighbours, stated honestly

The lane is not empty, and this README does not claim it is.

- GitHub: `MuhammadMurtuzaHussain/phishing-triage-skill` (0 stars)
  teaches an LLM agent to triage reported phishing emails like a
  SOC analyst, with sample emails and a test harness.
  `f25h-233/claude-code-sample-triage` (0 stars) does static
  analysis of malware/phishing sample files, not email triage.
- Agensi: "Phishing & BEC Incident Commander" ($9, inside the $50
  Cyber Defense Pack) is an eight-phase incident-command playbook
  for SOC analysts, email admins and finance teams. "Inbox Triage"
  (free) flags phishing as one feature of prioritising a whole
  inbox through Gmail/Outlook connectors.
- Elsewhere: `mlab-sh/mlab-claude` has a phishing-triage skill
  that calls the mlab.sh API (sender reputation, URL analysis).
  `DotWasi/pm-claude-skills` includes a "phishing triage" skill in
  its digital self-defense bundle. HumanRisk publishes an open
  DIY triage playbook, not a skill with scripts and tests.

The difference: deterministic stdlib checks, offline by design,
no API key, one saved email, one plain-English verdict, tested
(44 tests, fixtures with expected verdicts). The script contains
no network code at all, and a test asserts that.

## Honest limits

- A verdict is a heuristic score, not proof. A phish sent from a
  genuinely compromised real account can score SAFE.
- No live reputation check: the skill never fetches a URL or
  queries a blocklist, so a known-bad domain with no other signal
  is not caught on reputation alone.
- Lookalike detection only covers brands in
  `config/known-brands.json`.
- The registrable-domain split is naive (last two labels), so
  multi-part suffixes such as co.uk are approximate.
- False-positive and false-negative rates on a real inbox have
  NOT been measured. The fixtures are invented samples.

## Files

- `scripts/phish_triage.py` — the triage engine (stdlib only)
- `tests/test_phish_triage.py` — 44 tests
- `config/known-brands.json` — brands, allowlist, shorteners, TLDs
- `config/fixtures.json` — expected verdicts for the samples
- `samples/` — three fabricated .eml samples (PHISHING / SUSPICIOUS / SAFE)
- `docs/triage-rules.md` — every check, weight and edge case
- `docs/action-guide.md` — what to do for each verdict
- `research-notes.md` — demand numbers and the full lane check
- `review-notes.md` — adversarial review before the build

## License

MIT. Free, local, no API key.
