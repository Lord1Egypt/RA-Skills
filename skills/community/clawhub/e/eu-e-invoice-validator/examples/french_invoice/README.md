# Example: a French services invoice with a typo in the total (invented)

`invoice.xml` is a CII (Factur-X EN 16931) invoice from a web designer in Lyon to a bakery: 8 hours of maintenance
at 60.00 plus a year of hosting at 120.00, 20% VAT. Two mistakes on purpose:

- the total with VAT says 702.00, but 600.00 + 120.00 VAT is 720.00 (a typo);
- the buyer's SIREN is missing, one of the four mentions France made mandatory in September 2026.

```bash
python3 scripts/validate.py examples/french_invoice/invoice.xml --rules <EN 16931 rules zip> --out report
```

`report.md` is the result with the EN 16931 rules 1.3.17: NOT VALID, one error (BR-CO-15, with the figures), one
warning (the missing SIREN), a note on the VAT-on-debits mention and a table of the four French mentions,
followed by the invoice summary. The official XSLT run with Saxon reports the same single rule.
