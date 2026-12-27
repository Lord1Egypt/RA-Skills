# The official rule files

The skill doesn't ship the rules: it runs the files the standards bodies publish, so it is always as current as
the release you download. Leave the downloads zipped and put them in the skill's `rules/` folder, or point to them
with `--rules` (folders, zips and single `.sch` files all work; repeat `--rules` for several).

| Rule set | Who publishes it | Where | Files the skill looks for |
|---|---|---|---|
| EN 16931 (CEN/TC 434) | European Commission / CEN | github.com/ConnectingEurope/eInvoicing-EN16931/releases (source zip of the newest `validation-1.3.x` tag) | `EN16931-UBL-validation-preprocessed.sch`, `EN16931-CII-validation-preprocessed.sch` (or `CEN-EN16931-UBL.sch` / `-CII.sch` from Peppol) |
| XRechnung (Germany) | KoSIT | github.com/itplr-kosit/xrechnung-schematron/releases (`xrechnung-3.0.x-schematron-*.zip`) | `XRechnung-UBL-validation.sch`, `XRechnung-CII-validation.sch` |
| Peppol BIS Billing 3.0 | OpenPeppol | docs.peppol.eu/poacc/billing/3.0 (Downloads) and github.com/OpenPEPPOL/peppol-bis-invoice-3 (rules/sch) | `PEPPOL-EN16931-UBL.sch`, `PEPPOL-EN16931-CII.sch` |
| Factur-X / ZUGFeRD profiles | FNFE-MPE (France), FeRD (Germany) | the Factur-X / ZUGFeRD package from fnfe-mpe.org or ferd-net.de | pass the profile's `.sch` file with `--rules` (not yet tested with this engine: if it won't load, say so) |

Checked in December 2026: EN 16931 artefacts 1.3.17 (9 October 2026); XRechnung schematron 2.6.0 for XRechnung 3.0
(31 August 2026); Peppol BIS Billing 3.0 rules release 3.1.0 (November 2026); Factur-X 1.09.2 / ZUGFeRD 2.5.2
(4 August 2026).

## Which rules run

| BT-24 (specification identifier) says | Rule sets applied |
|---|---|
| `urn:cen.eu:en16931:2017` (Factur-X/ZUGFeRD EN 16931 or BASIC) | EN 16931 |
| `...#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0` | EN 16931 + XRechnung |
| `...#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0`, Peppol France | EN 16931 + Peppol |
| `urn:factur-x.eu:1p0:extended` (EXTENDED, EXTENDED-CTC-FR) | EN 16931 as warnings; the EXTENDED rules if given |
| `urn:factur-x.eu:1p0:minimum`, `...:basicwl` | not EN 16931 invoices: the profile's own rules if given |

Any other `.sch` given with `--rules` is applied to every invoice (for example a buyer's own CIUS rules).

## How the rules are run

`scripts/schematron.py` reads the Schematron files and evaluates every rule with the `elementpath` XPath library, the
way the official XSLT does: rules match in order within a pattern, variables are global, and the XSLT functions some
rule sets define (Peppol's check-digit functions) are interpreted from the file itself. Tested against the
publishers' own test suites: all 1,140 EN 16931 unit tests, all 1,075 Peppol unit tests, and identical results to the
official XSLT (run with Saxon) on the 63 sample invoices in the EN 16931 repository.

## Licences

The rule files stay under their publishers' licences and are not part of this skill: EN 16931 artefacts EUPL 1.2,
XRechnung schematron Apache 2.0, Peppol BIS by OpenPeppol (download it from OpenPeppol; it may not be redistributed
without their consent), Factur-X/ZUGFeRD by FNFE-MPE and FeRD.
