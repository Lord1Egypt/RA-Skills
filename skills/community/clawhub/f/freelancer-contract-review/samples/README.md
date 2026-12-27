# Samples

All sample contracts are invented text for testing the scanner.
They are not real client paper, and they are not legal advice.

- `safe-contract.md` — a clean freelance agreement. The scanner
  finds nothing: `scan safe-contract.md` exits 0.
- `abusive-contract.md` — the shape of paper freelancers actually
  get: sole-discretion payment, Net-90, IP on delivery, term-wide
  IP grab, unlimited revisions, terminate-anytime, worldwide
  12-month non-compete, uncapped indemnity. The scanner finds
  17 findings (7 walk-away, 10 fixable). See `sample-report.md`.
- `sample-nda.md` — generated with `nda --output sample-nda.md`;
  scans clean with `--type nda`.
- `sample-report.md` — the scanner's real text output on the
  abusive contract.
