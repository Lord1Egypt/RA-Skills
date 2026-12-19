# Create a virtual account

Create a virtual account with the BlindPay API, from customer prerequisites and required compliance fields to the webhooks that confirm approval.

Source: https://blindpay.com/docs/virtual-accounts-create

Creating a virtual account takes three steps: an approved customer, a few extra compliance fields on that customer, and one API call.

## Prerequisites

**Before you start:**

1. Create an account at https://app.blindpay.com/sign-up
2. Create a development instance (see essentials/instances.md)
3. Create your API key (see essentials/api-keys.md)

Before creating a virtual account:

1. [Create a customer](../getting-started/quickstart-payin.md) and wait until their `kyc_status` is `approved` (or `approved_rfi`).
2. Add a [blockchain wallet](../payins/blockchain-wallets.md) for that customer. This is where the stablecoins from each deposit land.
3. Fill in the required fields below on the customer.

## Required fields

These fields are required for every banking partner.

### For businesses

- `account_purpose`
- `business_type`
- `business_description`
- `business_industry` (NAICS code, see the [list](https://api.blindpay.com/reference#tag/available/GET/v1/available/naics))
- `estimated_annual_revenue`
- `publicly_traded`
- `source_of_wealth`
- `source_of_funds_doc_type` and `source_of_funds_doc_file`
- At least one business owner, with `ownership_percentage` and `title`

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "account_purpose": "business_expenses",
    "business_type": "corporation",
    "business_description": "Software development services",
    "business_industry": "541511",
    "estimated_annual_revenue": "0_99999",
    "publicly_traded": false,
    "source_of_wealth": "business_dividends_or_profits",
    "source_of_funds_doc_type": "business_income",
    "source_of_funds_doc_file": "https://example.com/source-of-funds.pdf",
    "owners": [
        {
            "id": "ub_000000000000",
            "ownership_percentage": 50,
            "title": "CTO"
        }
    ]
}'
```

### For individuals

- `account_purpose`
- `estimated_annual_revenue`
- `occupation`
- `source_of_wealth`
- `source_of_funds_doc_type` and `source_of_funds_doc_file`
- `proof_of_address_doc_type` and `proof_of_address_doc_file`

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "account_purpose": "personal_or_living_expenses",
    "estimated_annual_revenue": "0_99999",
    "occupation": "Software engineer",
    "source_of_wealth": "salary_or_wages",
    "source_of_funds_doc_type": "salary",
    "source_of_funds_doc_file": "https://example.com/source-of-funds.pdf",
    "proof_of_address_doc_type": "UTILITY_BILL",
    "proof_of_address_doc_file": "https://example.com/proof-of-address.pdf"
}'
```

If `account_purpose` is `other`, also send `account_purpose_other` describing the purpose (up to 512 characters).

### Europe and UK (IBAN) accounts

A `cj` account follows the same requirements as a `jpmorgan` account. On top of the fields above, BlindPay also checks the customer's identity and address data:

- Individuals: `first_name`, `last_name`, `date_of_birth`, `tax_id`, ID document (`id_doc_type`, `id_doc_country`, `id_doc_front_file`), `selfie_file` and a full address
- Businesses: `legal_name`, `tax_id`, `formation_date`, `website`, `incorporation_doc_file`, a full address, and every owner's name, date of birth, `tax_id`, ID document, proof of address and address

Missing customer fields fail with `missing_required_fields`; missing owner data fails with `vm_business_no_ubo_registered` or `vm_business_ubo_missing_required_fields`; missing CJ-specific data fails with `cj_customer_fields_required`. Each lists the missing fields in `errors`. See [Europe and UK (IBAN) accounts](virtual-accounts.md#europe-and-uk-iban-accounts) for how the account works.

## The request

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID, `re_000000000000` with your customer ID.

Set `banking_partner` to the account you want, for example `jpmorgan` for a US account or `cj` for a Europe and UK (IBAN) account. The [virtual accounts guide](virtual-accounts.md) lists every account type.

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/virtual-accounts \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
  "banking_partner": "jpmorgan",
  "token": "USDC",
  "blockchain_wallet_id": "bw_000000000000"
}'
```

The request also accepts an optional `partner_fee_id` (`pf_...`); see [partner fees](../essentials/partner-fees.md).

## Webhooks

| Event | Fires when |
| --- | --- |
| `virtualAccount.new` | The virtual account is created. |
| `virtualAccount.complete` | The account is `approved` and its deposit details are filled in. |

See [Webhooks](../essentials/webhooks.md) for signature verification and delivery details.

## Related

- [Virtual accounts](virtual-accounts.md): what it is, account types, and statuses
- [Bank transfer in](../payins/payins.md): how deposits into the account become payins
- [Blockchain wallets](../payins/blockchain-wallets.md): where settlement lands
- [Knowledge base: virtual account requirements](../kb/virtual-accounts.md): source of funds and source of wealth documents
