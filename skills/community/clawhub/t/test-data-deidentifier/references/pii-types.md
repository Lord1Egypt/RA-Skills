# Personal data types the profiler detects

| Type | Detected by | Notes |
|---|---|---|
| `email` | value pattern, column name | |
| `phone` | value pattern (9–15 digits with separators), column name | Numbers without separators are found by column name only |
| `us_ssn` | `ddd-dd-dddd` excluding never-issued ranges | |
| `uk_nino` | two letters, six digits, A–D | |
| `national_id` | a mix of SSNs and NI numbers in one column | Action `fake_id_auto` picks the fake by each value's format |
| `card_number` | 13–19 digits passing the Luhn check | |
| `iban` | country code + check digits, valid mod-97 | |
| `uk_sort_code`, `account_number` | pattern or column name | |
| `ip_address` | dotted quad | |
| `date_of_birth` | column name on a date column | Quasi-identifier |
| `date` | date values | Kept by default; consider shifting if dates identify events in a person's life |
| `first_name`, `last_name`, `full_name` | built-in name lists, capitalisation, column name | Lists are English-leaning: check names from other cultures by reading samples |
| `street_address` | house number + street word | |
| `postcode` | UK postcode or US ZIP | Quasi-identifier |
| `city`, `gender` | column name | Quasi-identifiers, kept by default |
| `free_text` | long text, or column name, with PII patterns inside | |
| `vehicle_id` | UK number plates, 17-character VINs, or a column name like `vrm`, `registration`, `plate` | Identifies the keeper; `fake_digits` keeps the format |
| `sensitive` | column names suggesting health, smoking, disability, ethnicity, religion, union membership, criminal records… | Special-category data: `redact` or `drop` unless the test really needs it |
| `occupation` | column name (`occupation`, `job_title`, `employer`) | Quasi-identifier; rare jobs identify people: `generalise_rare` |
| `identifier` | mostly unique values with an id-like column name, or a join key | Pseudonymised |
| `other` | none of the above | Kept: review these too |

## What the profiler can't know

- Identifiers specific to your business (policy, claim, member, employee, patient, loan numbers) unless the column
  name looks like an id.
- Whether a column is sensitive in context (health, ethnicity, religion, union membership, criminal records,
  salary, biometrics). Special-category data usually needs `drop`, `redact` or strong generalisation.
- Rare values that identify people on their own (a CEO's salary, a celebrity's postcode, a one-off diagnosis).
- Personal data in column names, file names or JSON blobs inside cells.
