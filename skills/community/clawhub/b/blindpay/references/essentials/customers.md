# Customers

People or businesses that send or receive payments and stablecoins through BlindPay.

Source: https://blindpay.com/docs/learn/customers

## What it is

A customer is an individual or business entity designated to interact with BlindPay. You can attach multiple bank accounts, blockchain wallets, and [BlindPay-managed wallets](../wallets/wallets.md) to a customer.

## How it works

For compliance and regulatory requirements, **every customer on your platform must be registered as a customer in BlindPay**. This is mandatory for transaction tracking and reporting. If any of your customers operate as money transmitters (entities that transfer funds on behalf of others), they must also register their end customers as customers in the system. This multi-level registration ensures complete transparency throughout the payment chain.

Every customer must complete a KYC process to verify their identity before sending or receiving funds.

### Required fields

We collect the following data per customer `type` (business, individual) and `kyc_type` (standard, enhanced). Fields marked with `*` are **optional**.

**Note:**

Existing customers can also carry `kyc_type: light`, a legacy tier BlindPay no longer issues. Creating a customer with `kyc_type: "light"` is always rejected, for both `individual` and `business`; you'll only see `light` on customers migrated from BlindPay's older KYC tiers. It still matters downstream: `light` customers are blocked from ACH, wire, and RTP bank accounts, see [Bank accounts](../payouts/bank-accounts.md).

**KYC/B Standard**

| Individual                                               | Business                                                                                 |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| First name                                               | Legal name                                                                               |
| Last name                                                | Tax ID (government id number)                                                            |
| Date of birth                                            | Formation date                                                                           |
| Email                                                    | Email                                                                                    |
| Country                                                  | Country                                                                                  |
| Tax ID (government id number)                            | Doing business as\*                                                                      |
| Phone number\*                                           | Website                                                                                  |
| IP Address\*                                             | IP Address\*                                                                             |
| Country                                                  | Country                                                                                  |
| Address 1                                                | Address 1                                                                                |
| Address 2\*                                              | Address 2\*                                                                              |
| City                                                     | City                                                                                     |
| State/province/region                                    | State/province/region                                                                    |
| Postal code                                              | Postal code                                                                              |
| ID Document - Country                                    | UBOS + Shareholders above 25% (everything from Standard KYC but no Phone and IP Address) |
| ID Document - Type (passport, id card, drivers license)  | Company Formation Document                                                               |
| ID Document - Front                                      | Proof of Ownership Document                                                              |
| ID Document - Back\*                                     | Proof of Address - Type                                                                  |
| Proof of Address - Type (utility bill, bank statement)\* | Proof of Address - Document                                                              |
| Proof of Address - Document\*                            |                                                                                          |
| Selfie File                                              |                                                                                          |

**KYC Enhanced** — everything from KYC/B Standard, plus:

| Individual                          |
| ----------------------------------- |
| Source of Funds Document Type       |
| Source of Funds Document File       |
| Purpose of Transactions             |
| Purpose of Transactions Explanation (only when the purpose is `other`) |
| Proof of Address - Type and Document (required on Enhanced and for Brazilian nationals) |

**Note:**

All customers from [high risk countries](../kb/supported-countries.md#high-risk-countries) must go through Enhanced KYC. Enhanced KYC individuals are manually verified by BlindPay's compliance team — this can take up to 1 business day and may require additional documents.

For document quality and submission guidelines, see [KYC Basics](../kb/kyc-basics.md#document-quality).

**Warning:**

When `country` is `US`, `state_province_region` must be exactly two capital letters (for example `NY`, not `New York`). This applies to the customer and to each business owner. Other countries accept the full region name.

`latitude` and `longitude` are optional fields you can send on customer create (latitude between -90 and 90, longitude between -180 and 180). BlindPay forwards them to its identity and fraud-review providers as extra signal; they don't change which KYC tier is required.

### Tax ID and document number

`tax_id` is the customer's tax ID in their own country: the country of `nationality` for individuals and `country_of_incorporation` for businesses. For example, a CPF or CNPJ for Brazil, an SSN, ITIN or EIN for the US, an RFC for Mexico and a CUIL or CUIT for Argentina.

To get the tax ID of a country before you build your form, call the public `GET /v1/available/tax-id` endpoint (no API key) with two query parameters:

| Parameter | Values |
| --- | --- |
| `country` | ISO 3166-1 alpha-2 code: the individual's `nationality` or the business's `country_of_incorporation` |
| `type` | `individual` or `business` |

It returns the `acronym` (like `CPF` or `CNPJ`), the full `name` (like `Cadastro de Pessoas Físicas`), the validation `regex` and `format`, the `normalization` BlindPay applies before matching, and a `zod_schema` you can paste into your form validation. `regex` is `null` for countries where BlindPay does not check the format.

`GET /v1/available/tax-id?country=BR&type=individual`

```json
{
  "country": "BR",
  "type": "individual",
  "acronym": "CPF",
  "name": "Cadastro de Pessoas Físicas",
  "regex": "^\\d{11}$",
  "format": "11 digits",
  "normalization": "Uppercase the value and remove every character that is not A-Z, a digit, Ñ or &, then match regex",
  "zod_schema": "z.string().transform(value => value.toUpperCase().replace(/[^A-Z\\d\\u00D1&]/g, '')).pipe(z.string().regex(/^\\d{11}$/, \"Enter a valid CPF (11 digits)\"))"
}
```

`GET /v1/available/tax-id?country=BR&type=business`

```json
{
  "country": "BR",
  "type": "business",
  "acronym": "CNPJ",
  "name": "Cadastro Nacional da Pessoa Jurídica",
  "regex": "^[A-Z0-9]{12}\\d{2}$",
  "format": "14 characters, the last 2 digits",
  "normalization": "Uppercase the value and remove every character that is not A-Z, a digit, Ñ or &, then match regex",
  "zod_schema": "z.string().transform(value => value.toUpperCase().replace(/[^A-Z\\d\\u00D1&]/g, '')).pipe(z.string().regex(/^[A-Z0-9]{12}\\d{2}$/, \"Enter a valid CNPJ (14 characters, the last 2 digits)\"))"
}
```

`id_doc_number` is the number printed on the uploaded identity document (passport, ID card, driver's license or residence permit). It can differ from `tax_id`, for example a passport number next to a CPF. It is optional today and **required from December 18, 2026** for new individual customers and for every new business owner (`owners[].id_doc_number`).

### Brazil-specific tax ID validation

| Customer | Rule |
| --- | --- |
| Individual with `nationality: "BR"` | `tax_id` must be a valid CPF, whatever ID document is uploaded and wherever the customer lives. There is no separate field for a foreign tax ID such as an SSN. |
| Individual with `id_doc_country: "BR"` and another or no `nationality` | `tax_id` must be a valid CPF. If `id_doc_type` is `ID_CARD`, a valid RG is also accepted. |
| Business with `country: "BR"` or `country_of_incorporation: "BR"` | `tax_id` must be a valid CNPJ. |

An invalid value returns `400 invalid_cpf_tax_id`, `400 invalid_cpf_or_rg_tax_id`, or `400 invalid_cnpj_tax_id`. The same checks run on both create and update.

### Onboarding profile fields

The API accepts a financial and business profile on create and update. These fields are **optional**, except the Brazil fields listed below. Amounts are integers in USD cents.

**Individual**

| Field | Values |
| --- | --- |
| `nationality` | ISO 3166-1 alpha-2 country code. Required from December 18, 2026 for new individual customers |
| `occupation` | Text, up to 255 characters. The dashboard offers `Employee`, `Public servant`, `Business owner or self-employed`, `Student`, `Retired` and `Unemployed` |
| `monthly_income_amount` | Integer, USD cents |
| `employer`, `net_worth_amount` | Optional. Text up to 255 characters, and integer USD cents. The dashboard no longer asks for them |
| `expected_monthly_volume` | `under_1k`, `1k_5k`, `5k_10k`, `10k_50k`, `50k_100k`, `over_100k` (ranges below) |
| `transaction_frequency` (per month) | `under_1`, `1_5`, `6_20`, `21_50`, `over_50` (ranges below) |
| `source_of_wealth` | `salary_or_wages`, `business_dividends_or_profits`, `investments`, `asset_sales`, `gambling`, `inheritance`, `affiliate_or_royalty_income`, `savings`, and the Brazil-only `income_tax_return`, `pro_labore`, `decore`, `employment_or_service_contract` and `deed`. Brazilian nationals cannot send `client_investor_contributions` or `charitable_contributions`, and only Brazilian nationals can send the Brazil-only values |

Each `expected_monthly_volume` band includes its lower bound and excludes its upper one, in USD per month. `transaction_frequency` counts whole transactions per month.

| `expected_monthly_volume` | USD per month |
| --- | --- |
| `under_1k` | under $1,000 |
| `1k_5k` | $1,000 to $4,999.99 |
| `5k_10k` | $5,000 to $9,999.99 |
| `10k_50k` | $10,000 to $49,999.99 |
| `50k_100k` | $50,000 to $99,999.99 |
| `over_100k` | $100,000 or more |

| `transaction_frequency` | Transactions per month |
| --- | --- |
| `under_1` | fewer than 1 |
| `1_5` | 1 to 5 |
| `6_20` | 6 to 20 |
| `21_50` | 21 to 50 |
| `over_50` | more than 50 |

**Business**

| Field | Values |
| --- | --- |
| `country_of_incorporation` | ISO 3166-1 alpha-2 country code |
| `business_activities` | Up to 12 items: `software_saas`, `ecommerce_retail`, `professional_services`, `financial_services`, `marketplace_platform`, `other`, or free text (80 characters each) |
| `business_activity_description` | Text, up to 2000 characters, expected with `other` |
| `no_website_reason`, `online_presence` | Text, up to 1000 characters each, for a business without a `website` |
| `operates_from` | `registered`, `ubo`, `operational` |
| `operational_address_declaration_doc_file` | File URL, expected with `ubo` or `operational` |
| `account_purposes` | `receive_customer_payments`, `send_vendor_payouts`, `convert_currencies`, `pay_suppliers`, `run_payroll`, `create_virtual_accounts`, `manage_expenses`, `issue_invoices`, `treasury_management`, `other` (describe it in `account_purpose_other`) |
| `client_profiles` | `b2c`, `smb`, `enterprise`, `financial_institutions`, `marketplaces`, `freelancers`, `non_profits`, `government` |
| `main_suppliers` | Text, up to 1000 characters |
| `monthly_payment_volume` | `under_10k`, `10k_50k`, `50k_250k`, `250k_500k`, `500k_1m`, `1m_5m`, `over_5m` (`over_250k` is deprecated) |
| `payments_per_month` | `1_10`, `11_50`, `51_250`, `over_250` |
| `prohibited_countries_confirmed` | Boolean |
| `cnpj_registration_doc_file` | File URL (PDF), Brazilian businesses |
| `source_of_wealth` | `business_dividends_or_profits`, `investments`, `asset_sales`, `client_investor_contributions`, `charitable_contributions`, `affiliate_or_royalty_income`, `savings`. A business incorporated in Brazil cannot send `salary_or_wages`, `inheritance`, `gambling` or the Brazil-only individual values |

**Both**

| Field | Values |
| --- | --- |
| `expected_transaction_countries` | List of ISO 3166-1 alpha-2 country codes |
| `source_of_funds_description` | Text, 30 to 1000 characters |
| `source_of_wealth_doc_file` | File URL (.jpg, .jpeg, .png or .pdf) |

For an individual with `nationality: "BR"`, the dashboard and the onboarding links require `source_of_funds_doc_type`, `source_of_wealth`, `occupation`, `estimated_annual_revenue`, `account_purpose`, `expected_monthly_volume`, `proof_of_address_doc_type` and `proof_of_address_doc_file`. For a business with `country_of_incorporation: "BR"`, they require `account_purpose`, `business_type`, `business_description`, `business_industry`, `estimated_annual_revenue` and `publicly_traded`. The API enforces the same fields on create from December 18, 2026, and returns `400 validation_failed` with the missing fields in `errors`.

Owners accept three more roles (`partner`, `legal_representative`, `attorney_in_fact`) and an optional `power_of_attorney_doc_file`. An owner whose `country` is `US` must send `tax_type` (`SSN` or `ITIN`) with a matching `tax_id`. Individuals and owners can also send `RESIDENCE_PERMIT` as `id_doc_type`. Upload files first with the [Upload](upload.md) endpoint.

```json
{
  "type": "individual",
  "nationality": "BR",
  "occupation": "Employee",
  "monthly_income_amount": 500000,
  "account_purpose": "personal_or_living_expenses",
  "expected_monthly_volume": "1k_5k",
  "transaction_frequency": "1_5",
  "expected_transaction_countries": ["BR", "US"],
  "source_of_funds_description": "Monthly salary as a software engineer at Acme Ltda",
  "source_of_wealth": "salary_or_wages",
  "source_of_wealth_doc_file": "https://files.blindpay.com/irpf-2025.pdf"
}
```

These fields are returned on the customer object and in customer webhooks.

### `additional_info`

`additional_info` is a list of supporting documents used for extended verification, most commonly to activate a USD virtual account. Each entry is `{ label, value }`, where `value` is typically a file URL from the [Upload](upload.md) endpoint and `label` is one of:

| Label |
| --- |
| `EIN_LETTER` |
| `KYC_PROVIDER_DOCUMENT` |
| `FLOW_OF_FUNDS` |
| `BANK_STATEMENT` |
| `TAX_RETURN` |
| `AUDITED_FINANCIALS` |
| `OPERATING_AGREEMENT` |
| `BOARD_RESOLUTION` |
| `CERTIFICATE_OF_GOOD_STANDING` |
| `BUSINESS_LICENSE` |
| `MSB_LICENSE` |
| `POWER_OF_ATTORNEY` |
| `TRUST_DEED` |
| `SHAREHOLDER_REGISTRY` |
| `BENEFICIAL_OWNER_DECLARATION` |
| `COMPLIANCE_QUESTIONNAIRE` |
| `PROOF_OF_EMPLOYMENT` |
| `REFERENCE_LETTER` |
| `OTHER` |

**Warning:**

`additional_info` is append-only on update. Existing entries are always kept even if you omit them from the request body; only entries beyond the current count get added. You can't remove or reorder an entry that's already saved through this field.

### Review timeline

| Verification Type | Review Timeline            |
| ----------------- | -------------------------- |
| KYC Standard      | ~60 seconds                |
| KYC Enhanced      | 3 hours to 1 business day  |
| KYB Standard      | 3 hours to 1 business day  |

### Statuses

Every customer has a KYC status indicating the current state of their verification:

- **`verifying`**: KYC is being processed
- **`approved`**: KYC verified and approved
- **`rejected`**: KYC rejected
- **`deprecated`**: a legacy status from before the receivers-to-customers migration; you won't see this on customers created going forward
- **`pending_review`**: an Enhanced KYC customer was approved by BlindPay's identity vendor but is held for manual compliance review before the final decision; the customer can't transact yet
- **`awaiting_contract`**: a legacy status kept only for backward compatibility with older records; not set on new customers
- **`compliance_request`**: compliance team opened a [Request for Information](rfi.md) and is waiting for additional documents or clarifications; the customer is paused
- **`approved_rfi`**: the customer is approved and fully operational, but has an open [Request for Information](rfi.md#approved-with-an-open-rfi) they still need to answer

On creation the status is `verifying`. The update timeline depends on the KYC type:

- **KYC Standard**: after ~60 seconds the status typically becomes `approved` or `rejected` automatically. When our compliance team needs to review manually, it stays `verifying` until they decide.
- **KYC Enhanced & KYB Standard**: always require manual review, so the status stays `verifying` until review completes.

When KYC is rejected, BlindPay returns feedback in the `kyc_warnings` or `fraud_warnings` field explaining what to correct. To retry after a rejection, create a brand new customer with corrected information — an update to the rejected customer does not run KYC again.

#### Conditional approval for Brazilian businesses

A Brazilian business whose registered activity code (CNAE) does not match its stated activity can be approved on the condition that the CNAE is corrected. In that case the customer object carries a `cnae_condition` with `status: "pending"`, the `expected_cnaes` codes or prefixes, and the `due_at` deadline, and the customer is fully approved in the meantime. Show the deadline to your customer so they can update the CNAE with their accountant. At `due_at` BlindPay rechecks the public CNPJ record. If it now matches, `cnae_condition.status` becomes `passed`. If it still does not, `kyc_status` becomes `rejected`, a `CNAE_MISMATCH` entry is added to `kyc_warnings`, and a `customer.update` webhook is sent.

#### Virtual account pre-approval

Compliance can clear a customer for virtual accounts before any account exists, so you can show your customer that a virtual account is available and open it later in a single call.

Send the virtual account data when you create or update the customer: `account_purpose`, `source_of_wealth`, the identity and address documents and, for a business, its beneficial owners (see [Create Virtual Account](../virtual-accounts/virtual-accounts-create.md) for what each banking partner needs). Once at least one banking partner's requirements are met, the customer object carries a `virtual_account_preapproval` with `status: "in_review"` and compliance reviews that data together with the KYC/KYB case. No virtual account is created at this stage.

| `virtual_account_preapproval.status` | Meaning |
| --- | --- |
| `in_review` | Data is complete for the listed `banking_partners` and compliance is reviewing it. |
| `approved` | A virtual account created for this customer on one of the listed `banking_partners` skips the compliance stage and goes straight to the bank in `verifying`. |
| `rejected` | Compliance declined, see `rejection_reason`. Update the customer data to be reviewed again. |

The field is absent while the customer does not carry enough data for any banking partner. Every status change sends a `customer.update` webhook. Updating a reviewed field (identity, address, documents, business details or owners) clears the decision and the customer goes back to `in_review`; edits to other fields keep it. The bank still performs its own verification after creation, so the account becomes `approved` with real routing and account numbers only after that step.

### Limits

Transfer limits are calculated on the stablecoin amount transferred. Each customer has separate limits for payouts (sending) and payins (receiving).

|                 | KYC Standard | KYB Standard | KYC Enhanced |
| --------------- | ------------ | ------------ | ------------ |
| Per transaction | US$ 10,000   | US$ 30,000   | US$ 50,000   |
| Daily           | US$ 50,000   | US$ 100,000  | US$ 100,000  |
| Monthly         | US$ 100,000  | US$ 250,000  | US$ 500,000  |

### Check remaining limits

The default limits above are the ceiling. To see how much of that ceiling a customer has left, call:

```bash [cURL]
curl --request GET \
  --url https://api.blindpay.com/v1/instances/in_000000000000/limits/customers/re_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

```json
{
  "success": true,
  "limits": {
    "payin": { "daily": 500000, "monthly": 2000000 },
    "payout": { "daily": 300000, "monthly": 1000000 }
  }
}
```

Each number is what's left, in USD cents, not what's been used: the customer's daily/monthly limit minus their completed volume in that window. Day and month boundaries are UTC calendar day and month, not a rolling 24-hour or 30-day window, and only `completed` payins and payouts count. A value can go negative, for example right after a [limit increase](limit-increase.md) request is approved for less than the customer had already used under the previous, higher limit. Returns `404 customer_not_found` if the customer doesn't exist in this instance.

**Warning:**

**Note**: These limits are set for compliance purposes and can be increased upon submission of additional documentation. See [Limit increase](limit-increase.md) for the full flow.

## Prerequisites

**Before you start:**

1. Create an account at https://app.blindpay.com/sign-up
2. Create a development instance (see essentials/instances.md)
3. Create your API key (see essentials/api-keys.md)
4. Accept the Terms of Service and get your `tos_id` (see essentials/terms-of-service.md)

## Create a customer

To let people fill in their own KYC or KYB on a hosted page instead, see [Onboarding links](https://blindpay.com/docs/learn/onboarding-links).

You can check the required fields in the [BlindPay API Docs](https://api.blindpay.com/reference#tag/customers/POST/v1/instances/{instance_id}/customers).

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID.

```bash [Standard KYC]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers \
  --header 'Authorization: Bearer YOUR_SECRET_TOKEN' \
  --header 'Content-Type: application/json' \
  --data '{
    "tos_id": "<replace_with_your_tos_id>",
    "type": "individual",
    "kyc_type": "standard",
    "email": "email@example.com",
    "tax_id": "12345678",
    "address_line_1": "8 The Green",
    "address_line_2": "#12345",
    "city": "Dover",
    "state_province_region": "DE",
    "country": "US",
    "postal_code": "02050",
    "ip_address": "127.0.0.1",
    "phone_number": "+13022006100",
    "proof_of_address_doc_type": "UTILITY_BILL",
    "proof_of_address_doc_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/v4-460px-Get-Proof-of-Address-Step-3-Version-2.jpg.jpeg",
    "first_name": "John",
    "last_name": "Doe",
    "date_of_birth": "1998-01-01T00:00:00Z",
    "nationality": "US",
    "id_doc_country": "US",
    "id_doc_type": "PASSPORT",
    "id_doc_number": "A12345678",
    "id_doc_front_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/1000_F_365165797_VwQbNaD4yjWwQ6y1ENKh1xS0TXauOQvj.jpg",
    "selfie_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/selfie.png"
  }'
```

```bash [Enhanced KYC]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers \
  --header 'Authorization: Bearer YOUR_SECRET_TOKEN' \
  --header 'Content-Type: application/json' \
  --data '{
    "tos_id": "<replace_with_your_tos_id>",
    "type": "individual",
    "kyc_type": "enhanced",
    "email": "email@example.com",
    "tax_id": "123456788",
    "address_line_1": "8 The Green",
    "address_line_2": "#12345",
    "city": "Dover",
    "state_province_region": "DE",
    "country": "US",
    "postal_code": "02050",
    "ip_address": "127.0.0.1",
    "phone_number": "+13022006100",
    "proof_of_address_doc_type": "UTILITY_BILL",
    "proof_of_address_doc_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/v4-460px-Get-Proof-of-Address-Step-3-Version-2.jpg.jpeg",
    "first_name": "John",
    "last_name": "Doe",
    "date_of_birth": "1998-01-01T00:00:00Z",
    "nationality": "US",
    "id_doc_country": "US",
    "id_doc_type": "PASSPORT",
    "id_doc_number": "A12345678",
    "id_doc_front_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/1000_F_365165797_VwQbNaD4yjWwQ6y1ENKh1xS0TXauOQvj.jpg",
    "selfie_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/selfie.png",
    "source_of_funds_doc_file": "https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/source-of-funds.jpg",
    "source_of_funds_doc_type": "business_income",
    "purpose_of_transactions": "business_transactions",
    "purpose_of_transactions_explanation": "I am using the money for my personal expenses."
  }'
```

```bash [Standard KYB]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers \
  --header 'Authorization: Bearer YOUR_SECRET_TOKEN' \
  --header 'Content-Type: application/json' \
  --data '{
    "tos_id": "<replace_with_your_tos_id>",
    "type": "business",
    "kyc_type": "standard",
    "email": "test@blindpay.com",
    "tax_id": "123456",
    "address_line_1": "8 The Green",
    "city": "Dover",
    "state_province_region": "DE",
    "country": "US",
    "postal_code": "19901",
    "phone_number": "+13022006336",
    "proof_of_address_doc_type": "UTILITY_BILL",
    "proof_of_address_doc_file": "https://files.blindpay.com/1767022801827-icon.png",
    "legal_name": "Test Inc.",
    "alternate_name": "Test",
    "formation_date": "2000-01-01T00:00:00.000Z",
    "website": "https://test.com",
    "owners": [
      {
        "role": "beneficial_controlling",
        "title": "CEO",
        "ownership_percentage": 100,
        "first_name": "John",
        "last_name": "Doe",
        "date_of_birth": "2000-01-01T00:00:00.000Z",
        "tax_type": "SSN",
        "tax_id": "536804398",
        "address_line_1": "5th Avenue",
        "city": "Manhattan",
        "state_province_region": "NY",
        "country": "US",
        "postal_code": "",
        "id_doc_country": "US",
        "id_doc_type": "PASSPORT",
        "id_doc_number": "A12345678",
        "id_doc_front_file": "https://files.blindpay.com/1767022774904-blindpay-square.svg",
        "proof_of_address_doc_type": "UTILITY_BILL",
        "proof_of_address_doc_file": "https://files.blindpay.com/1767022787021-icon.png"
      }
    ],
    "incorporation_doc_file": "https://files.blindpay.com/1767022793017-icon.png",
    "proof_of_ownership_doc_file": "https://files.blindpay.com/1767022796322-icon.png"
  }'
```

### Testing scenarios

By default all customers created in `development` instances are automatically approved. To test a rejection, use `Fail` as the first name (individuals) or legal name (businesses).

## Retrieve a customer

```bash [cURL]
curl --request GET \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

The response includes `is_tos_accepted`, a boolean computed by comparing the customer's stored terms-of-service acceptance against the version currently in effect. If BlindPay updates the terms after the customer accepted, this flips to `false` even though the customer didn't do anything differently; see [Accepting a new version](terms-of-service.md#accepting-a-new-version).

**Note:**

`id` and `customer_id` are always the same value on a customer. `customer_id` is the current name; `id` is kept for backward compatibility with integrations built before the receivers-to-customers rename. Use either field, they never diverge.

## List customers

```bash [cURL]
curl --request GET \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

Without any pagination parameter, the response is a plain array of customers. Pass `limit`, `starting_after`, or `ending_before` and the response shape changes to a paginated object instead:

```json
{
  "data": [ /* customers */ ],
  "pagination": { "has_more": false, "next_page": null, "prev_page": null }
}
```

Filter the list with query parameters:

| Parameter | Description |
| --- | --- |
| `customer_name` | Matches against first + last name or legal name. Takes priority over `full_name` if you send both. |
| `full_name` | Same match as `customer_name`, kept for backward compatibility. |
| `status` | Filter by `kyc_status`. |
| `customer_id` | Exact match on a single customer's `id`. |
| `bank_account_id` | Only customers holding this bank account. Returns an empty list if the bank account doesn't belong to the instance. |
| `country` | Exact match on the customer's `country`. |
| `limit`, `starting_after`, `ending_before` | Cursor pagination. Omit all three to get the bare array above. |

## Update a customer

`PUT /instances/{instance_id}/customers/{id}` updates a customer's fields. An update does not run KYC again. On a `rejected` customer the document files are locked: changing one fails with `409` `customer_rejected_documents_locked`, so create a new customer with the corrected documents instead.

## Delete a customer

`DELETE /instances/{instance_id}/customers/{id}` removes a customer and sends the `customer.delete` webhook.

## Related

- [Wallets](../wallets/wallets.md) · [Bank Accounts](../payouts/bank-accounts.md) · [Blockchain Wallets](../payins/blockchain-wallets.md)
- [KYC Basics](../kb/kyc-basics.md) · [Requests for Information](rfi.md)
