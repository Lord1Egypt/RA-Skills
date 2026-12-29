# CSV column names the converter recognises

Header names are matched without regard to case, and `_` counts as a space (`Address_Line_1` = `address line 1`).
When a file has more than one column for the same thing, the first name in the list below wins (so a country
code column is used before a country name column).

| What | Accepted column names |
|---|---|
| Party name | `name`, `beneficiary`, `beneficiary name`, `creditor`, `creditor name`, `debtor`, `debtor name`, `party`, `party name`, `account name`, `vendor name`, `supplier name`, `payee`, `payee name`, `company name`, `customer name` |
| Reference | `id`, `ref`, `reference`, `party id`, `customer id`, `vendor id`, `supplier id`, `vendor number`, `supplier number` (without one, the row number is used) |
| Country | `country code`, `country/region code`, `iso country`, `iso country code`, `ctry`, `country`, `country/region` (a two-letter code or a country name) |
| BIC (country hint) | `bic`, `swift`, `bic code`, `swift code`, `bic/swift`, `swift/bic`, `bicfi` |
| Address lines | `address`, `addr`, `adrline`, `address line`, `street address`, each optionally followed by a digit (`address 1`, `address2`, `adrline3`, `street address 1`) |
| Street (already split) | `street`, `street name`, `strtnm` |
| Building number | `building number`, `house number`, `bldgnb` |
| Postcode | `postcode`, `post code`, `postal code`, `zip`, `zip code`, `zip/postal code`, `postal/zip code`, `pstcd` |
| Town | `town`, `city`, `town/city`, `twnnm` |
| State, province, county | `state`, `province`, `region`, `county`, `state/province`, `ctrysubdvsn` |

Where the country comes from, in order: the address text itself, the country column, the BIC's country (letters 5
and 6), then `--country-hint`. A country taken from a BIC is the bank's country, not always the party's, so those
rows are marked medium confidence and listed under "Check these" in the report.

If a file has address-line columns, those are parsed (with postcode and town columns added if present). If it has
only the already-split columns, they are checked and passed through as they are.

In XML, the country hint comes from the BIC of the party's agent: `DbtrAgt` for `Dbtr` and `UltmtDbtr`, `CdtrAgt`
for `Cdtr` and `UltmtCdtr` (`BICFI` or `BIC`), or from an institution's own BIC for an agent's address. It is used
only when the address has no `Ctry` element and names no country.
