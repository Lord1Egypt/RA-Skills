# Tests

Run from the skill folder:

```text
python3 -m unittest tests.test_contract_scan -v
```

Stdlib `unittest` only, no installed packages. Each test drives the
real CLI through `subprocess` against the sample contracts.

Covered: safe contract clean (0 findings), abusive contract
(17 findings: 7 walk-away, 10 fixable), verbatim quotes, walk-away
IDs, kill fee / net-90 / IP-before-payment flags, missing-clause
checks on a tiny contract, report boundary, JSON shape, NDA
generation + clean NDA scan, checklist output, missing-file
exit code, severity sorting.
