<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/customs-guide.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Customs Declaration Guide

This document covers creating customs declarations for international shipments. A customs declaration is required whenever sender and recipient are in different countries.

---

## Overview

International labels require customs documentation before the shipment can be created. On the hosted MCP the customs data travels inline:

1. **Build the customs items** as inline objects -- one per distinct product in the shipment.
2. **Build the customs declaration** -- holds the items inline in `items` and contains the certifications.
3. **Pass the declaration inline** in the shipment's `customs_declaration` field.

`CreateCustomsItem` and `CreateCustomsDeclaration` exist and store reusable objects, but the hosted MCP cannot use their object_ids: the declaration's `items`, `CreateShipment.customs_declaration`, and each `CreateBatch` shipment's `customs_declaration` accept inline objects only. Do not call them as part of a label or batch workflow.

**Who is responsible.** Shippo passes the customs data to the carrier; it does not check that a shipment meets export or import rules. The shipper, through the person named in `certify_signer`, certifies that the declaration is accurate and that export filing requirements are met (the commercial invoice prints that statement over their name). The importer is responsible for import rules, duties and taxes, and the carrier can require more details or refuse a shipment. Tell the user this once, when you build their first customs declaration. Do not give legal advice: for customs or trade questions, point the user to a trade attorney or a customs broker.

---

## Step 1: Build Customs Items

Build one inline item object per distinct item type in the shipment. The fields are the same ones `CreateCustomsItem` takes.

### Required Fields

| Field | Type | Description |
|---|---|---|
| `description` | string | Plain-language description of the item (e.g., "cotton t-shirt") |
| `quantity` | integer | Number of units |
| `net_weight` | string | Total weight of this line item, that is quantity times the weight per unit (as a string, e.g., "1.5") |
| `mass_unit` | string | One of: `g`, `kg`, `lb`, `oz` |
| `value_amount` | string | Total declared value of this line item, that is quantity times the value per unit (as a string, e.g., "75.00") |
| `value_currency` | string | ISO 4217 currency code (e.g., `USD`, `EUR`, `GBP`) |
| `origin_country` | string | ISO 3166-1 alpha-2 code of the country where the item was made, not the country it ships from (e.g., `US`, `CN`). If the user has not said, ask. |

### Optional Fields

| Field | Type | Description |
|---|---|---|
| `tariff_number` | string | HS/HTS harmonized tariff code (6-10 digits). Required by most carriers. Ask the user if not provided. |
| `hs_code` | string | HS code of the item. Used only when `tariff_number` is not provided; if both are sent, `tariff_number` is used. |
| `sku_code` | string | SKU or product code |
| `eccn_ear99` | string | Export Control Classification Number, required on some exports from the United States |
| `metadata` | string | Free-form metadata |

### Example

```json
{
  "description": "Cotton t-shirt, blue, size M",
  "quantity": 3,
  "net_weight": "0.9",
  "mass_unit": "lb",
  "value_amount": "45.00",
  "value_currency": "USD",
  "origin_country": "US",
  "tariff_number": "6109100012"
}
```

### HS / Tariff Codes

HS (Harmonized System) codes classify goods for customs. They are typically 6 digits internationally, extended to 8-10 digits for country-specific tariff schedules (HTS in the US).

**USPS requires 6-digit HS codes on ALL international commercial shipments (as of September 2025). FedEx and DHL strongly recommend them. Shipments without HS codes risk delays or rejection.** USPS Postal Bulletin 22682: effective September 1, 2025, items containing goods of a commercial nature need at minimum the 6-digit WCO HS code for each item, unless the individual country listing specifies otherwise.

- If the user does not know the HS code, ask them to describe the product. These 4-digit headings are starting points only; the code you send must have at least 6 digits:
  - Clothing: 6109 (t-shirts), 6110 (sweaters), 6204 (women's suits/trousers)
  - Electronics: 8471 (computers), 8517 (phones), 8528 (monitors)
  - Books: 4901
  - Toys: 9503
  - Cosmetics: 3304
- If unsure, the user should consult their country's tariff schedule or a customs broker.

---

## Step 2: Build the Customs Declaration

Build the declaration as an inline object with the items from step 1 inline in `items` (the hosted MCP does not accept customs item object_ids there). The fields are the same ones `CreateCustomsDeclaration` takes.

### Required Fields

| Field | Type | Description |
|---|---|---|
| `certify` | boolean | Must be `true`. Certifies the information is accurate. A declaration sent with `false`, or without it, is refused. |
| `certify_signer` | string | Full name of the person certifying the declaration. Use the name the user gives; never invent one or copy an example name. |
| `contents_type` | string | Type of shipment contents. See values below. |
| `non_delivery_option` | string | What to do if the package is undeliverable. See values below. |
| `items` | array | Array of inline customs item objects (description, quantity, net_weight, mass_unit, value_amount, value_currency, origin_country, plus optional tariff_number or hs_code). |

### Optional Fields

| Field | Type | Description |
|---|---|---|
| `contents_explanation` | string | Required if `contents_type` is `OTHER`. Free-text explanation. |
| `exporter_reference` | string | Exporter reference number |
| `importer_reference` | string | Importer reference number |
| `invoice` | string | Invoice number |
| `license` | string | Export license number |
| `certificate` | string | Certificate number |
| `notes` | string | Additional notes |
| `eel_pfc` | string | Electronic Export License or Post Office Filing Citation. Values: `NOEEI_30_37_a`, `NOEEI_30_37_h`, `NOEEI_30_37_f`, `NOEEI_30_36`, `AES_ITN` (when `AES_ITN` is used, put the ITN in `aes_itn`). **Strongly recommended for US-origin shipments** -- USPS will warn if absent. Most US exports use `NOEEI_30_36` (Canada) or `NOEEI_30_37_a` (other destinations, when no single Schedule B code is valued over $2,500); see EEL/PFC for US Exports below for the per-code test and when EEI must be filed in AES instead. |
| `aes_itn` | string | AES ITN reference of the shipment. Required if `eel_pfc` is `AES_ITN`. |
| `incoterm` | string | Incoterms trade term (e.g., `DDP`, `DDU`, `DAP`, `FCA`). Some carriers require this to return rates. |
| `b13a_filing_option` | string | Canada export declaration (B13A, filed through CERS) option. Values: `FILED_ELECTRONICALLY`, `SUMMARY_REPORTING`, `NOT_REQUIRED`. When set, `b13a_number` is also required. |
| `b13a_number` | string | The API documents that this must be provided if and only if `b13a_filing_option` is provided: the Proof of Report (POR) number for `FILED_ELECTRONICALLY`, the Summary ID number for `SUMMARY_REPORTING`, or the exemption number for `NOT_REQUIRED`. |
| `exporter_identification` | object | `eori_number`, and `tax_id` with `number` and `type` (`EIN`, `VAT`, `IOSS`, or `ARN`). Used for an IOSS number on EU shipments. |
| `duties_payor` | object | Who pays duties: `type` (`SENDER`, `RECIPIENT`, or `THIRD_PARTY`), `account`, and `address`. Only accepted for FedEx shipments. |
| `metadata` | string | Free-form metadata |

### contents_type Values

| Value | When to Use |
|---|---|
| `MERCHANDISE` | Commercial goods being sold |
| `GIFT` | Gifts with no commercial value |
| `SAMPLE` | Product samples |
| `RETURN_MERCHANDISE` | Returned merchandise |
| `HUMANITARIAN_DONATION` | Humanitarian aid or donations |
| `DOCUMENTS` | Paper documents only |
| `OTHER` | Anything else (must provide `contents_explanation`) |

### non_delivery_option Values

| Value | Meaning |
|---|---|
| `RETURN` | Return the package to sender if undeliverable |
| `ABANDON` | Abandon the package (carrier disposes of it) |

If the user does not specify, ask them. `RETURN` is the safer default for valuable goods.

### Example

```json
{
  "certify": true,
  "certify_signer": "Jane Smith",
  "contents_type": "MERCHANDISE",
  "non_delivery_option": "RETURN",
  "items": [
    {
      "description": "Cotton t-shirt, blue, size M",
      "quantity": 3,
      "net_weight": "0.9",
      "mass_unit": "lb",
      "value_amount": "45.00",
      "value_currency": "USD",
      "origin_country": "US",
      "tariff_number": "6109100012"
    }
  ],
  "invoice": "INV-2024-0042",
  "eel_pfc": "NOEEI_30_37_a"
}
```

---

### Commercial Invoice

Shippo automatically generates 3 copies of the commercial invoice for international shipments. The invoice URL is returned in the transaction response after label purchase.

---

## Step 3: Attach to Shipment

When calling `CreateShipment`, include the full customs declaration as an inline object in the `customs_declaration` field (the hosted MCP validates this field as an inline object, not an object_id string). For batches, inline it in each batch shipment's `shipment.customs_declaration`.

```json
{
  "address_from": { ... },
  "address_to": { ... },
  "parcels": [ ... ],
  "customs_declaration": { ... }
}
```

---

## Address Requirements for International Shipments

The sender address (`address_from`) needs:
- `phone` -- required by carriers for customs processing
- `email` -- required by USPS on the sender at label purchase; include it for other carriers when the user has one

The recipient address (`address_to`) must also include `phone`: international shipments need a phone number for both sender and recipient.

If either address is missing these fields, ask before proceeding.

---

## Batch Processing with Customs

When processing a CSV batch that includes international rows:

1. Identify international rows by comparing `sender_country` and `recipient_country`.
2. For each international row, build inline customs items from the row data (use `package_description` for the item description, `package_weight` for net_weight, `declared_value` for value_amount).
3. Build one inline customs declaration per international row. Do not call `CreateCustomsItem` or `CreateCustomsDeclaration` for this; the batch takes the declaration inline.
4. Include the full declaration as an inline object in each batch shipment's `shipment.customs_declaration` field (not an object_id string).
5. Ask the user once for shared values: `contents_type`, `non_delivery_option`, `certify_signer`, and, if the CSV has no column for where the items were made, `origin_country`. Reuse across all international rows unless the CSV provides per-row values. Never fill `origin_country` from `sender_country`.

---

## Common Issues

### Missing HS/Tariff Code
Most carriers require tariff_number for customs clearance. If omitted, the shipment may be delayed or rejected at customs. Always ask the user for this value.

### Value Declaration
Under-declaring item values is illegal and can result in fines or seizure. Ensure `value_amount` reflects the actual market value of the goods.

### EEL/PFC for US Exports
The `eel_pfc` code is part of the declaration the shipper certifies, so propose a code and let the user confirm it before any purchase.

Propose `NOEEI_30_36` (Canada) or `NOEEI_30_37_a` (other destinations), unless one of these applies:

- A single Schedule B code is valued over $2,500. The test is per code, not per shipment: add up the items that share a code. Schedule B codes have 10 digits; if you only have shorter codes, group the items by the code you have, and if a group is over $2,500, ask the user for the full code or treat the shipment as needing EEI.
- The destination is Cuba, Iran, North Korea or Syria.
- The user says the goods need an export license, or the shipment goes to Canada only to be stored there or moved on to another country.

If one applies, explain that EEI must be filed in AES before shipping, ask the user for the ITN, set `eel_pfc` to `AES_ITN`, and put the ITN in `aes_itn`.

In the purchase confirmation, name the code and what it claims (for example, `NOEEI_30_37_a`: no EEI filing, because no Schedule B code in the shipment is valued over $2,500), and ask the user to confirm that the goods need no export license and that no other EEI requirement applies. Buy the label only after that yes. If the user changes the code, rebuild the declaration and create a new shipment. Whether a shipment needs EEI is the exporter's responsibility, not Shippo's, and the cases above are the common ones, not the full list: if the user is unsure, suggest they ask a customs broker before buying.

Sources (official text on eCFR; Cornell's LII at law.cornell.edu/cfr/text/15 has the same text in an easier layout):
- [15 CFR 30.37(a)](https://www.ecfr.gov/current/title-15/part-30/section-30.37#p-30.37(a)): the low-value exemption, per Schedule B or HTS code, whatever the shipment's total (`NOEEI_30_37_a`)
- [15 CFR 30.36](https://www.ecfr.gov/current/title-15/part-30/section-30.36): the Canada exemption, which does not cover goods stored in or passing through Canada to a third country (`NOEEI_30_36`)
- [15 CFR 30.2(a)(1)(iv)](https://www.ecfr.gov/current/title-15/part-30/section-30.2#p-30.2(a)(1)(iv)): exports that need EEI at any value; its note covers Country Groups E:1 and E:2
- [15 CFR 758.1(b)](https://www.ecfr.gov/current/title-15/part-758/section-758.1#p-758.1(b)): when the EAR requires EEI
- [15 CFR Part 30](https://www.ecfr.gov/current/title-15/part-30): the full Foreign Trade Regulations

### Restricted and Prohibited Items
The Shippo API does not enforce import/export restrictions (see Who is responsible above). The user is responsible for ensuring their goods are legal to ship to the destination country. If the user mentions shipping batteries, liquids, food, plants, or weapons, advise them to check destination country import regulations.

---

## Decision Trees

### contents_type Selection

Use this logic to determine `contents_type` when the user does not specify:

1. Is the user selling the items? --> `MERCHANDISE`
2. Is it a gift with no commercial value? --> `GIFT`
3. Is it a product sample? --> `SAMPLE`
4. Are the contents paper documents only? --> `DOCUMENTS`
5. Is it a return/exchange of previously purchased goods? --> `RETURN_MERCHANDISE`
6. Is it a charitable/humanitarian donation? --> `HUMANITARIAN_DONATION`
7. None of the above? --> `OTHER` (must also provide `contents_explanation`)

When in doubt, ask the user. `MERCHANDISE` is the most common value.

### Incoterms Selection

Incoterms define who pays duties and taxes. Use this logic:

- **B2C e-commerce (default):** `DDU` (Delivered Duty Unpaid) -- the recipient pays duties/taxes on delivery. This is the standard default.
- **Seller prepays duties/taxes:** `DDP` (Delivered Duty Paid) -- the sender pays all duties and taxes. Not supported by USPS (always DDU). Supported by UPS, FedEx, DHL.
- **FedEx/DHL warehouse or third-party handoff:** `FCA` (Free Carrier) -- seller delivers to a named place (carrier facility). Used for B2B or drop-ship scenarios.
- **DAP (Delivered at Place):** Available for DHL Express, FedEx, and DPD UK; similar to DDU. If expecting DAP for other carriers, use `DDU`. `eDAP` is available for DPD UK only.

If the user does not specify, use `DDU` for B2C shipments. If the user says they want to prepay duties for their customers, use `DDP`.
