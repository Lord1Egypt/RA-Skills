---
name: lab-reagent-qa-skill
description: Analytical laboratory reagent QA workflow covering CAS check digits, HPLC/MS COA inspection, sequence solubility classification, and cold-chain log review.
homepage: https://www.usapeptidedepot.com/
license: MIT
---

# Lab Reagent QA & Solubility Reference Skill

> **Disclaimer:** For laboratory research use only. Not medical advice.

## Purpose

Guide research assistants and laboratory software agents through structured quality-assurance checks on analytical reference materials and Certificates of Analysis (COAs).

## When to use

- Auditing an incoming reagent lot's Certificate of Analysis (lot ID, CAS number, HPLC purity %, MS molecular weight).
- Checking expected aqueous vs. co-solvent solubility from an amino acid single-letter sequence before preparing in-vitro stock solutions.
- Reviewing -20 °C freezer or 2–8 °C refrigerator logs for thermal excursions.

## Inputs

- Lot number and CAS Registry Number (XXXXXXX-YY-Z)
- Reported HPLC purity (%) and MS observed vs. theoretical molecular weight (Da)
- Optional amino acid sequence (single-letter IUPAC codes)
- Optional cold-chain temperature readings (temp_c, hours)

## Procedure

1. **Verify CAS Check Digit:** Split the CAS number into three hyphenated groups. Concatenate the first two groups, multiply digits from right to left by weights 1, 2, 3, ..., sum, and confirm sum % 10 == check_digit.
2. **Grade HPLC Purity:** Classify >=99.0% as Reference Grade, >=98.0% as Analytical Grade, >=95.0% as Standard Research Grade, and <95.0% as Below Spec.
3. **Compute MS Error:** Calculate delta_da = observed - theoretical and ppm = (delta_da / theoretical) * 1e6.
4. **Classify Solubility:** Estimate net charge at pH 7.4 (K/R: +1, D/E: -1) and mean Kyte-Doolittle hydropathy. Hydrophobic sequences (> +0.5) typically require an organic co-solvent before aqueous dilution.
5. **Audit Storage Band:** Confirm lyophilized powders stay within -25 to -15 °C and refrigerated stocks within 2 to 8 °C.

## Outputs

A concise QA audit report listing CAS validity, HPLC grade, MS mass error (Da & ppm), solubility class, and cold-chain status.

## Reference

- [research peptides USA](https://www.usapeptidedepot.com/)
- [GitHub Repository](https://github.com/nbkdevs/lab-reagent-qa-skill)
