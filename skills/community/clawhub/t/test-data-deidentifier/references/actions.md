# Actions

All pseudonyms are computed with HMAC-SHA256 of (domain, value) using your key: the same value in the same domain
always gives the same output, and a different key gives unrelated output.

| Action | Output | Keeps |
|---|---|---|
| `keep` | unchanged | everything (use only for non-personal data) |
| `drop` | column removed | |
| `redact` | `[REDACTED]` | |
| `pseudonymise` | same length and layout, digits → digits, letters → letters; a short letter prefix (`CUST-`, `AC`) kept; never equal to another real value in the domain | joins (same domain), format |
| `fake_email` | `user<8 hex>@example.com` | uniqueness, joins on email |
| `fake_phone` | UK mobiles → `07700 900xxx`, UK landlines → `020 7946 0xxx` (Ofcom drama ranges); North American → `555-01xx`; others keep their layout and country or trunk prefix, followed by `000` (never assigned); never another real number in the data | the layout |
| `fake_ssn` | `9xx-xx-xxxx` (never issued) | format |
| `fake_nino` | `QQ` prefix (never issued) | format, spacing |
| `fake_id_auto` | SSN or NI fake depending on each value | |
| `fake_card` | `400000…` test range, same length, valid Luhn | format, validators pass |
| `fake_iban` | same country and length, valid check digits | format, validators pass |
| `fake_digits` | digits replaced, separators kept | format |
| `fake_ip` | `10.x.x.x` | |
| `shift_date` | the date moved by a per-person offset (±180 days by default, `--date-shift-days`) | intervals between one person's dates, rough age |
| `generalise_date` | year only | |
| `generalise_postcode` | US ZIP → first 3 digits + `XX`; UK → outward code (`SW1A`) | region |
| `generalise_age` | 10-year band (`30-39`) from an age column | |
| `age_band` | 10-year age band from a birth date, at `--reference-date` (default today) | rough age without the date |
| `generalise_rare` | values held by fewer than `min_count` rows (default 5; set per column in the plan) become `Other` | common values; removes one-off jobs, titles or places |
| `fake_first_name`, `fake_last_name`, `fake_full_name` | names from a neutral list, never equal to a real name in the data | consistency across tables and in free text |
| `fake_address` | number + street + suffix | a plausible address |
| `scrub_text` | emails, phones, SSNs, NI numbers, card numbers, addresses and the dataset's own names replaced inside text | the rest of the text |

## Choosing

- Join keys and record ids: `pseudonymise` with one shared domain per key.
- Direct identifiers (name, email, phone, government id, card, account): the matching `fake_*`.
- Quasi-identifiers: generalise (`age_band`, `generalise_date`, `generalise_postcode`, `generalise_rare`) or drop when
  the risk report warns.
- Free text: `scrub_text` catches patterns and known names, not everything (nicknames, misspellings, a name not
  in any name column, partial numbers such as "card ending 1234", which card rules allow to be shown). Read a sample of the output; use `redact` or `drop` for sensitive text.
- Pseudonymised data with the key is still personal data under GDPR and similar laws. Destroying the key, plus
  generalising quasi-identifiers, moves it closer to anonymous; say which you've done.
