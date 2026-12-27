# E-invoice check: invoice.xml

**Result: NOT VALID**: 1 error(s), 1 warning(s).

- Format: CII CrossIndustryInvoice from XML
- Specification (BT-24): EN 16931 (core) `urn:cen.eu:en16931:2017`
- Rules applied: EN 16931 1.3.17 (810 rules)

## Errors (must be fixed)

1. **BR-CO-15** (EN 16931): The total with VAT (BT-112) isn't the total without VAT plus the VAT.
   - Here: the invoice says 702.00; its own figures give 720.00 (difference -18.00)
   - Fix: Recalculate the totals.
   - Technical details: fields BT-112 Invoice total amount with VAT; BT-109 Invoice total amount without VAT; BT-110 Invoice total VAT amount | at `/CrossIndustryInvoice` | official text: [BR-CO-15]-Invoice total amount with VAT (BT-112) = Invoice total amount without VAT (BT-109) + Invoice total VAT amount (BT-110).

## Warnings

1. **FR-SIREN** (France 2026): The buyer's SIREN (BT-47) is missing
   - Here: a new mandatory mention for invoices between French businesses (issuers: large and mid-size companies from 1 Sep 2026, SMEs and micro-enterprises from 1 Sep 2027)

## Notes

1. **FR-DEBITS** (France 2026): No VAT point code (BT-8)
   - Here: for services, if the seller opted for VAT on debits the invoice must say so in BT-8

## France 2026 mentions

| Mention | On this invoice |
|---|---|
| Buyer SIREN (BT-47) | missing |
| Category of operation (BT-23) | S1 |
| Delivery address (BG-15) | none given |
| VAT due point (BT-8) | not given |

## The invoice

- CrossIndustryInvoice F-2026-0142, issued 2026-12-02, due 2027-01-01, type 380, currency EUR
- Seller: Atelier Lumen SARL (VAT FR11999999998, reg. 999999998), 12 rue de l'Exemple, 69002, Lyon, FR
- Buyer: Boulangerie des Halles SAS, 4 place du Marche, 69003, Lyon, FR

| Line | Item | Qty | Net price | VAT | Amount |
|---|---|---|---|---|---|
| 1 | Website maintenance, December | 8 HUR | 60.00 | S 20% | 480.00 |
| 2 | Web hosting, 2027 | 1 C62 | 120.00 | S 20% | 120.00 |

| VAT category | Rate | Taxable | VAT |
|---|---|---|---|
| S (standard rate) | 20% | 600.00 | 120.00 |

Totals (EUR): lines 600.00, without VAT 600.00, VAT 120.00, with VAT 702.00, paid -, **due 702.00**
Payment: means 58, account FR7630006000011234567890189, reference -

Checked with the official rule files named above, run by this skill's own engine; not a certificate of compliance.