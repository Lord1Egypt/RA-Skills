# Collateral Score

Collateral risk for lenders: adjusted market values, depreciation forecast, risk flags, a risk tier (A–D), and a suggested maximum LTV. Must be enabled for the account.

## Single vehicle

```
POST https://api.carsxe.com/v1/vehicle/collateral-score?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"vin":"...","mileage":42000,"zip":"20878","loan_term_months":48}
```

| Name | Required | Notes |
| --- | --- | --- |
| `vin` | yes | 17 characters |
| `mileage` | yes | Current odometer in miles, 0 to 1,000,000, as a number |
| `zip` | yes | 5-digit US ZIP code, as a string |
| `loan_term_months` | no | Whole number, 1 to 96. Adds `depreciation_forecast.at_loan_maturity` |

Ask for `mileage` and `zip` if the user did not give them. Do not guess.

### Present

- `lending_recommendation`: `risk_tier`, `suggested_max_ltv` (percent), `manual_review_recommended`, `reasons`, `confidence`
- `current_values` and `depreciation_forecast`
- `risk_flags`: highlight each one that is true. `null` means the source was unavailable, **not** that the vehicle is clean
- `data_gaps`: always list what the score could not see

For HTTP 502 or 504, retry once only when the body has `retryable: true`, after the `Retry-After` header.

HTTP 404 means there is no market value for this VIN, or the API is not enabled for the account. Read `message` to see which.

## Batch submit

Scores 1 to 500 vehicles. Async: submit → poll status. One batch runs per account at a time.

```
POST https://api.carsxe.com/v1/vehicle/collateral-score/batch?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"vehicles":[{"vin":"...","mileage":42000,"zip":"20878","loan_term_months":48}],"webhook_url":"https://..."}
```

Each vehicle takes the same fields as a single score. `webhook_url` is optional and must be a public HTTPS URL. Include it only if the user provided one.

Each vehicle can count as usage. Tell the user how many vehicles you will submit before you call this.

Return `batch_id`, `status`, and `total`. HTTP 409 means another batch is still running: wait for it to finish. Do not automatically retry a submit that timed out or returned 5xx, because the vehicles may already be charged. Tell the user instead.

## Batch status and results

```
GET https://api.carsxe.com/v1/vehicle/collateral-score/batch?key=$CARSXE_KEY&batch_id={BATCH_ID}&source=openclaw
```

The parameter is `batch_id`, not `batchId` as in Recalls Batch. Poll every 30–60 seconds until `status` is `completed`. While it is `processing`, show `processed` of `total`.

`results` appears when the batch is `completed`, in submission order. Show successes and failures separately. A failed entry has `vin`, `status`, and `message`. Resubmit it only if it has `retryable: true` and the user agrees.
