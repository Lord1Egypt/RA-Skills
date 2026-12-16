<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/address-formats.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Address Formats

Shippo uses two address field naming conventions (v1 and v2) depending on the endpoint. This document clarifies which format to use where.

---

## V1 Field Names

Used by: `CreateShipment` (inline addresses), `CreateLiveRate`, `CreateBatch`, `CreateManifest`, `CreateOrder`

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Full name |
| `company` | No | Company name |
| `street1` | Yes | Street address line 1 |
| `street2` | No | Apt, suite, unit, etc. |
| `street3` | No | Third address line, accepted only for USPS international and UPS shipments. On the hosted MCP only `CreateOrder` addresses declare it; the inline address schemas for `CreateShipment`, `CreateLiveRate`, `CreateBatch`, and `CreateManifest` do not |
| `city` | Yes | City |
| `state` | Depends | State/province (required for US, CA, AU; optional for many other countries). On the hosted MCP the key is required for every operation above except `CreateOrder`; see Country-Specific Address Notes |
| `zip` | Depends | Postal code (required for most countries; not used by some, e.g., IE, HK). On the hosted MCP the key is required for every operation above except `CreateOrder`; see Country-Specific Address Notes |
| `country` | Yes | ISO 3166-1 alpha-2 country code |
| `phone` | No* | Phone number |
| `email` | No* | Email address |
| `is_residential` | No | Boolean, whether the address is residential |

*International shipments need a phone number on both sender and recipient. USPS requires `phone` and `email` on the sender for any label purchase.

### V1 Inline Address Example (for CreateShipment)

```json
{
  "name": "Jane Smith",
  "street1": "731 Market St",
  "street2": "#200",
  "city": "San Francisco",
  "state": "CA",
  "zip": "94103",
  "country": "US",
  "email": "jane@example.com",
  "phone": "+1-555-123-4567"
}
```

---

## V2 Field Names

Used by: `CreateAddress`, `ValidateAddress`

Returned by: `ParseAddress`

| Field | Required | Description |
|---|---|---|
| `name` | Depends | Full name. Required by `CreateAddress`; optional on `ValidateAddress`; not returned by `ParseAddress` |
| `organization` | No | Company or organization name |
| `address_line_1` | Yes | Street address line 1 |
| `address_line_2` | No | Apt, suite, unit, etc. |
| `city_locality` | Depends | City. Not required by `CreateAddress`. `ValidateAddress` needs it for international addresses and for US addresses sent without `postal_code`. |
| `state_province` | Depends | State/province |
| `postal_code` | Depends | Postal code |
| `country_code` | Yes | ISO 3166-1 alpha-2 country code |
| `phone` | No | Phone number (`CreateAddress` only, not a `ValidateAddress` parameter; `ParseAddress` may return it) |
| `email` | No | Email address (`CreateAddress` only, not a `ValidateAddress` parameter; `ParseAddress` may return it) |
| `address_type` | No | One of `unknown`, `residential`, `commercial`, `po_box`, `military` (`CreateAddress` only) |

### V2 Address Example (for CreateAddress)

```json
{
  "name": "Jane Smith",
  "address_line_1": "731 Market St",
  "address_line_2": "#200",
  "city_locality": "San Francisco",
  "state_province": "CA",
  "postal_code": "94103",
  "country_code": "US",
  "email": "jane@example.com",
  "phone": "+1-555-123-4567"
}
```

---

## Parse Response Format

`ParseAddress` returns v2 field names, including `country_code` when the input string contains a country (for example `US`). If `country_code` comes back empty, ask the user for the country before passing the result to `CreateAddress` or converting to v1 for `CreateShipment`.

Example parse response fields:
```json
{
  "address_line_1": "731 Market St",
  "address_line_2": "#200",
  "city_locality": "San Francisco",
  "state_province": "CA",
  "postal_code": "94103",
  "country_code": "US"
}
```

---

## Converting Between V1 and V2

When you get a parse result (v2) and need to use it in `CreateShipment` (v1):

| V2 Field | V1 Field |
|---|---|
| `address_line_1` | `street1` |
| `address_line_2` | `street2` |
| `city_locality` | `city` |
| `state_province` | `state` |
| `postal_code` | `zip` |
| `country_code` | `country` |

`name`, `phone`, and `email` use the same field name in both versions. v1 `company` becomes v2 `organization`, and v1 `is_residential` (boolean) becomes v2 `address_type` (`unknown`, `residential`, `commercial`, `po_box`, or `military`). v2 addresses have only `address_line_1` and `address_line_2`; v1 `street3` has no v2 equivalent.

---

## Country-Specific Address Notes

### State/Province
- **Required:** US, CA, AU, CN, IN, MX, BR
- **Optional/Unused:** Most European countries (FR, DE, IT, ES, NL, etc.), GB, JP, SG

### Postal Code
- **Formats vary by country:**
  - US: 5 digits or ZIP+4 (e.g., `94103` or `94103-1234`)
  - CA: A1A 1A1 (letter-digit-letter space digit-letter-digit)
  - GB: Complex format (e.g., `SW1A 2AA`, `EC1A 1BB`, `W1D 3QU`)
  - DE/FR/IT/ES: 5 digits
  - AU: 4 digits
  - JP: 7 digits with hyphen (e.g., `123-4567`)
- **Not used:** Some countries do not use postal codes (e.g., IE for older addresses, HK, AE). On `CreateAddress` and `ValidateAddress`, omit `postal_code`. On the hosted MCP, the inline v1 address schema for `CreateShipment`, `CreateLiveRate`, `CreateManifest`, and `CreateBatch` lists `state` and `zip` as required, so the keys cannot be omitted there; if the destination has no postal code or state, ask the user what to send rather than inventing a value.

### Phone Numbers
- Include country code prefix for international shipments (e.g., `+1` for US, `+44` for UK, `+49` for DE).
- Required for international shipments by all major carriers.
