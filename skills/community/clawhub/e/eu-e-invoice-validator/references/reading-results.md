# Reading the results

## Verdicts

| Result | Meaning | What to tell the person |
|---|---|---|
| VALID | No rule flagged fatal failed in the rule sets applied | Fine to send or accept, as far as those rules go |
| VALID FOR THE RULES APPLIED | Valid, but a rule set the invoice claims (XRechnung, Peppol) wasn't available | Add those rules for a full check |
| NOT VALID | At least one error | List the fixes. Errors from official rules mean a platform will reject it; an IBAN, SIREN or SIRET error alone means the data is wrong although a platform may accept it |
| NOT FULLY CHECKED | The EN 16931 rules weren't available, or the profile (MINIMUM, BASIC WL, EXTENDED) needs its own rules | Say what's missing and how to add it |
| NOT AN E-INVOICE | An ordinary PDF, a ZUGFeRD 1.0 file, an Order-X order, broken XML | Ask the sender for a structured e-invoice |

## Rule names

- `BR-nn`: the core EN 16931 rules (mandatory fields). `BR-CO-nn`: calculations and conditions. `BR-S-`, `BR-Z-`,
  `BR-E-`, `BR-AE-`, `BR-IC-`, `BR-G-`, `BR-O-`: rules per VAT category. `BR-CL-nn`: code lists. `BR-DEC-nn`: decimals.
- `UBL-CR-`, `UBL-SR-`, `CII-SR-`, `CII-DT-`: syntax rules (an element EN 16931 doesn't use, or used twice).
- `PEPPOL-EN16931-R…`, `PEPPOL-COMMON-R…` and country prefixes (`DK-R-`, `NO-R-`, `SE-R-`, `IT-R-`, `NL-R-`, `GR-R-`):
  Peppol rules. `BR-DE-`, `BR-DEX-`, `BR-TMP-`: XRechnung rules (messages in German).
- `FR-…`, `SIREN`, `SIRET`, `IBAN`, `PDF-PROFILE`, `XR-VERSION`, `LINE-AMOUNT`: checks this skill adds. IBAN, SIREN
  and SIRET are errors (wrong check digit); the others are warnings or notes.
- Levels: errors (must be fixed), warnings (should be fixed), notes (information only).
- When BR-CO-14 and BR-CO-15 fire together and the VAT breakdown adds up, one figure is wrong: the total VAT (BT-110).
  The report's fix says which value it should be.
- `LINE-AMOUNT` (quantity x net price / base quantity + line charges - allowances isn't the line amount) has no
  EN 16931 rule; Peppol checks it as PEPPOL-EN16931-R120. A few official sample files fail it too.

## The errors people hit most

| Rule | Usual cause | Fix |
|---|---|---|
| BR-CO-10 to BR-CO-16 | Totals rounded per line in one place and on the total in another | Recalculate totals from the lines; round each line to 2 decimals first |
| BR-CO-17, BR-S-08 | VAT computed per line instead of per rate | Compute VAT per VAT rate on the summed base, rounded to 2 decimals |
| BR-CO-09 | VAT number written without its country prefix | Write e.g. FR11999999998, DE123456789 (Greece uses EL) |
| BR-S-02, BR-AE-02, BR-IC-02 | Missing VAT number for the VAT category used | Add the seller's (and for reverse charge / intra-EU, the buyer's) VAT number |
| BR-AE-10, BR-E-10 | Reverse charge or exemption without a reason | Add BT-120 text or a BT-121 VATEX code (e.g. VATEX-EU-AE) |
| BR-61 | Bank transfer without an account | Add the IBAN |
| BR-CL-23 | Units like "pcs", "h", "Stk." | Use UN/ECE codes: C62 piece, HUR hour, DAY day, KGM kg, LTR litre, MTR metre |
| PEPPOL-EN16931-R003 | No buyer reference or order number | Ask the buyer for their reference |
| BR-DE-15 | No Leitweg-ID for a German public buyer | Ask the buyer for it; it goes in BT-10 |

## Codes

- **Invoice type (BT-3)**: 380 invoice, 381 credit note, 384 corrected invoice, 389 self-billed invoice, 386 prepayment
  invoice, 326 partial invoice.
- **VAT category (BT-118, BT-151)**: S standard rate, Z zero rated, E exempt, AE reverse charge, K intra-EU supply,
  G export outside the EU, O outside the scope of VAT, L Canary Islands, M Ceuta and Melilla.
- **Payment means (BT-81)**: 30 credit transfer, 58 SEPA credit transfer, 59 SEPA direct debit, 49 direct debit,
  48 bank card, 10 cash.
- **VAT point (BT-8)**: UBL 3 / CII 5 = invoice date (VAT on debits), UBL 35 / CII 29 = delivery date, UBL 432 /
  CII 72 = payment date (VAT on receipts).

## France 2026

Since 1 September 2026 every business in France must be able to receive e-invoices through an approved platform;
large and mid-size companies issue them from that date, SMEs and micro-enterprises from 1 September 2027. Accepted
formats: UBL, CII and Factur-X (BASIC, EN 16931, EXTENDED; BASIC WL for a transition period; not MINIMUM).

New mandatory mentions, as the DGFiP maps them to EN 16931:

| Mention | Field | This skill checks |
|---|---|---|
| Buyer's SIREN | BT-47, scheme 0002 | present for a French buyer; 9 digits with a valid check digit |
| Category of operation (goods, services, both) | BT-23 "cadre de facturation", first letter B, S or M (e.g. B1, S1, M1) | present and starting with B, S or M |
| Delivery address, if different from the buyer's | BG-15 | noted when the category is goods or mixed and none is given |
| Option for VAT on debits | BT-8 | shows the value; noted when absent on a services invoice |

SIRETs (14 digits) are checked too; a SIRET sent with scheme 0002 (meant for the 9-digit SIREN) gets a warning.
