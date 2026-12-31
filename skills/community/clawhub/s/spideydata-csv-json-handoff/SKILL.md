---
name: spideydata-csv-json-handoff
description: Review a CSV to JSON handoff before import. Use to verify that each CSV record becomes one object and that long identifiers, leading zeros, empty strings and significant spaces survive a text-only conversion.
---

# Compare CSV values with decoded JSON strings

Use approved local files or the fictional example. Make no network requests. Do not open a live importer, execute field contents, fetch linked data or edit the source. Remove private identifiers and customer details before sharing a sample. Keep the working copies separate from any spreadsheet-safe report.

## Establish the handoff rules

Confirm the delimiter, encoding, header row, record order and whether the receiving system accepts all values as strings. This check expects a UTF-8 CSV and one JSON array of objects in source order. If a destination requires typed values, keep a separate conversion plan and the original strings. Get the field mapping before changing any types.

Parse CSV using a proper reader. Quoted commas, embedded newlines and doubled quotes belong to the decoded field. Preserve spaces in data cells. See the [CSV record format in RFC 4180](https://www.rfc-editor.org/rfc/rfc4180.html). Confirm how the source represents blank records and line endings. Record any skipped blank lines or normalized line endings before claiming an exact match.

Require a nonempty header row. Treat duplicate names, empty or whitespace-only names and names with leading or trailing whitespace as errors. Preserve exact spelling and case. Report the offending column numbers and wait for corrected headers. Never trim, rename, combine or drop conflicting keys silently. Reject malformed quotes and rows whose field count differs from the header. These checks are part of this handoff agreement.

## Built-in example

Three fictional orders have four fields each. The first note is present and empty. The final note has two spaces on both sides. Use the two local blocks as input and candidate output.

```csv
sku,order_id,price,note
0017,9007199254740993,12.50,
0021,9007199254740995,0.00,"Tea, green"
0030,9007199254740997,4.20,"  gift  "
```

```json
[
  {"sku":"0017","order_id":"9007199254740993","price":"12.50","note":""},
  {"sku":"0021","order_id":"9007199254740995","price":"0.00","note":"Tea, green"},
  {"sku":"0030","order_id":"9007199254740997","price":"4.20","note":"  gift  "}
]
```

## Verify every field

1. If JSON is absent, create a candidate array locally with a JSON serializer and every decoded CSV field as a string. If supplied, parse the candidate with a reader that reports duplicate object names before they can be overwritten. Stop on ambiguous names or invalid JSON. Reject a missing or extra record. Each array element must be an object with exactly the header names. Object member order can vary.
2. Match by one-based data record number. If rows were reordered, ask for a stable unique key and verify it in both files before rematching. Compare decoded text exactly without trimming or numeric conversion. A present empty field must be the empty string. Count missing keys, nulls and non-string values separately. The text null stays a four-letter string.
3. Compare prices and IDs as text. A numeric conversion can lose a leading zero or decimal scale. The first order ID exceeds the integer range commonly represented exactly by binary64. See [RFC 8259 on JSON numbers and strings](https://www.rfc-editor.org/rfc/rfc8259.html). For a second check, the [CSV to JSON converter](https://kieapi.com/tools/csv-to-json) accepts the CSV block.
4. For every mismatch report the source record, field, type and discrepancy with the minimum safe evidence. Distinguish decoded values from their JSON escape sequences. Keep the original CSV for file-level comparisons.

## Return a review CSV

Output one row per source record. Count checked fields, string values, empty strings and exact matches. List unmatched records and conversion blockers separately. A match applies only to the supplied files and cannot establish that an external importer will preserve these values.

All twelve values in the example match. One is empty. The first price stays 12.50 and the second note contains one comma. As a negative check, replace only the first empty note with JSON null in a scratch copy. Row one then has three exact matches and one type error. Keep the example report based on the original candidate.

```csv
record,fields_checked,string_values,empty_strings,exact_matches,check
```

Compare the example with the [worked CSV](https://kieapi.com/skill-packages/spideydata-csv-json-handoff/json-field-review.csv). Use UTF-8 CSV. Quote fields containing commas, quotes or line breaks and double embedded quotes. Keep report counts numeric and data values as text. For spreadsheets, prefix untrusted text starting with a control character or a formula marker (`=`, `+`, `-`, `@`, including after whitespace) with an apostrophe.
