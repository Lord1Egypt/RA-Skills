# HMRC categories and their codes

From HMRC's "Making Tax Digital for Income Tax: quarterly update direction" (updated 27 March 2026). Use the code
in `records.csv`; the reports show HMRC's wording.

## Self-employment (`"type": "self-employment"`)

| Code | HMRC category | Typical bank lines |
|---|---|---|
| `turnover` | Turnover | customer payments, card and online sales payouts (Stripe, SumUp, Square, PayPal) |
| `other_income` | Other business income | grants, commission or other business income that isn't sales |
| `cost_of_goods` | Cost of goods bought for resale or goods used | materials and stock (Screwfix, Toolstation, wholesalers) |
| `subcontractors` | Construction industry - payments to subcontractors | CIS subcontractors listed in business.json |
| `staff` | Wages, salaries, and other staff costs | wages, employer PAYE and pension |
| `car_van_travel` | Car, van, and travel expenses | fuel, parking, trains, van insurance and repairs |
| `premises` | Rent, rates, power, and insurance costs | workshop rent, business rates, business energy, business insurance |
| `repairs` | Repairs and maintenance of property and equipment | repairs to premises, tools, equipment |
| `office` | Phone, fax, stationery, and other office costs | phone, broadband, post, stationery, software |
| `advertising` | Advertising | ads, directories, Checkatrade, leaflets, website promotion |
| `entertainment` | Business entertainment costs | meals or events for clients (recorded here; not tax-deductible, sorted out at year end) |
| `loan_interest` | Interest on bank and other loans | the interest part of business loan repayments, overdraft interest |
| `bank_charges` | Bank, credit card and other financial charges | account fees, card-processing fees |
| `professional_fees` | Accountancy, legal and other professional fees | accountant, solicitor |
| `other_expenses` | Other business expenses | anything allowable that fits nowhere else |

## UK property (`"type": "uk-property"`)

| Code | HMRC category | Typical bank lines |
|---|---|---|
| `rent_income` | Total rent | rent from tenants or passed on by the letting agent |
| `other_property_income` | Other income from property | charges to tenants for services, other property income |
| `lease_premiums` | Premiums for the grant of a lease | |
| `reverse_premiums` | Reverse premiums and inducements | |
| `rent_rates_insurance` | Rent, rates, insurance and ground rents | landlord insurance, ground rent, council tax for empty periods |
| `property_repairs` | Property repairs and maintenance | plumber, electrician, decorating, replacing like for like |
| `nonres_finance` | Non-residential property finance costs | interest on loans for commercial property |
| `property_fees` | Legal, management and other professional fees | letting agent fees, accountant, legal fees for a new tenancy |
| `services` | Costs of services provided, including wages | bills you pay for tenants (energy, water, cleaning, gardening) |
| `property_travel` | Travel expenses | travel to and from the property for the letting business |
| `other_property_expenses` | Other allowable property expenses | gas safety and EPC certificates, deposit scheme, adverts, bank charges |
| `res_finance` | Residential property finance costs | the INTEREST part of a buy-to-let mortgage (always reported on its own) |
| `res_finance_bf` | Residential finance costs brought forward | unused finance costs from earlier years (from the last tax return, not the bank) |

## Foreign property (`"type": "foreign-property"`)

| Code | HMRC category |
|---|---|
| `foreign_rent` | Total rents and other receipts |
| `foreign_premiums` | Premiums for the grant of a lease |
| `foreign_expenses` | Allowable property expenses (rent, repairs, legal fees, cost of services provided) |

## Statuses (not categories)

| Status | Meaning |
|---|---|
| `business` | counted, in the category given |
| `personal` | not business: own shopping, drawings, tax payments, mortgage capital, bank interest received |
| `transfer` | money moved between the person's own accounts, or paying off a credit card |
| `duplicate` | the same transaction loaded twice |
| `receipt-matched` | a receipt whose bank payment is already counted |
| `ignore` | anything else to leave out (say why in `note`) |
