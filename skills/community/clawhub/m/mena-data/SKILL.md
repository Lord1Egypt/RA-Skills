---
name: mena-data
description: Collect MENA job and used-car listings, and read government pay scales and Qatar property sales, from MENA Data Report with the user's prepaid API key. Use when the user wants Morocco or MENA job or car listings, public-sector pay scales, Qatar property sales, or any MENA Data Report dataset.
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - MDR_API_KEY
      bins:
        - curl
    primaryEnv: MDR_API_KEY
    homepage: https://app.menadatareport.com/docs
---

# MENA Data Report

MENA datasets paid from the user's prepaid USD wallet, bought one of two ways (each dataset's `served_as`):

- `tool` (jobs and cars): no saved records. The user runs a collection from the source, pays per record collected, and the results belong to that user alone.
- `records` (government pay scales, Qatar's registered property sales): saved records, read with GET /records. When a dataset has an `attribution`, show it with the data: its licence requires it.

Base URL: `https://app.menadatareport.com/api/v1`

## Key

- Read the key from the `MDR_API_KEY` environment variable and send it as `Authorization: Bearer $MDR_API_KEY`.
- Never put the key in a URL: the request is refused with `key_in_url`.
- If `MDR_API_KEY` is not set, ask the user to create a key at https://app.menadatareport.com/keys and set it.

## Main calls

1. **List datasets** (free, no key). Note each dataset's `slug`, `served_as`, `fields` (with examples), `filters` and `price`.

   ```sh
   curl -s https://app.menadatareport.com/api/v1/datasets
   ```

2. **Balance** before you spend.

   ```sh
   curl -s https://app.menadatareport.com/api/v1/balance -H "Authorization: Bearer $MDR_API_KEY"
   ```

3. **Run a collection** (tool datasets: jobs and cars). Get a free quote, ask the user to agree to a spending cap, start the job, poll it, then read the results.

   ```sh
   curl -s -X POST https://app.menadatareport.com/api/v1/quotes -H "Authorization: Bearer $MDR_API_KEY" -H "Content-Type: application/json" \
     -d '{"dataset": "ma-jobs", "source": "rekrute", "max_records": 200}'
   curl -s -X POST https://app.menadatareport.com/api/v1/jobs -H "Authorization: Bearer $MDR_API_KEY" -H "Content-Type: application/json" \
     -H "Idempotency-Key: <new uuid>" -d '{"quote_id": "<quote_id>", "max_spend_usd": 0.20}'
   curl -s https://app.menadatareport.com/api/v1/jobs/<job_id> -H "Authorization: Bearer $MDR_API_KEY"
   curl -s "https://app.menadatareport.com/api/v1/jobs/<job_id>/results?limit=100" -H "Authorization: Bearer $MDR_API_KEY"
   ```

   - Each dataset's `sources[].fresh_collection` gives the price per 1,000 and the most one job may collect (`null`: not on demand). Send `source` when a dataset has several.
   - Use a new Idempotency-Key per collection and the same one to retry. Poll the job every `retry_after_seconds` until it is completed or failed.
   - Only delivered records are charged; the rest of the reservation comes back. Only this user's workspace can read the results, again and for free.
   - The user starts each collection and is responsible for using its results in line with each source site's terms and the law, data protection law included.

4. **Preview** (records datasets; free, no key, 20 rows) when you only need to see what the data looks like. A tool dataset has no preview: its `fields` carry examples.

   ```sh
   curl -s https://app.menadatareport.com/api/v1/datasets/ma-pay-scales/preview
   ```

5. **Get records** (records datasets; charged). Use only the filters listed for the dataset; text filters match exactly, numbers are whole numbers. A tool dataset answers `collect_on_request`.

   ```sh
   curl -s "https://app.menadatareport.com/api/v1/datasets/ma-pay-scales/records?scale=general&limit=20" \
     -H "Authorization: Bearer $MDR_API_KEY"
   ```

   - `limit` is 100 by default and at most 1000. Use a small limit (about 20) while exploring.
   - For the next page, pass `next_cursor` as `cursor`. It is `null` on the last page.
   - Each response gives `new_records`, `charged_usd` and `balance_usd`. Tell the user what a call cost.

## Cost

- Collections (`price.model` is `per_record_collected`): each source's `fresh_collection.per_1000_records_usd` for every record delivered, at least `price.minimum_charge_usd` per collection; a failed run costs nothing. The quote's `max_cost_usd` is the most it can cost. Ask the user before starting one.
- Saved records (`price.model` is `per_record`): records the user has not paid for in the last 30 days cost `price.per_1000_records_usd`; re-reading them is free. Ask the user before pulling more than a few thousand records.
- Government pay scales (`price.model` is `per_country`, slugs ending in `-pay-scales`): the first page that returns rows costs `price.per_country_usd` once and opens that whole country for `price.access_months` months (`unlock_expires_at`); every read after that is free. Ask the user before opening a country.

## Errors

Every error is `{"error": {"code", "message", "hint"}}`. Follow the hint, and:

- `missing_api_key` (401): MDR_API_KEY is not set or not sent. Ask the user for a key from the API keys page.
- `invalid_api_key` (401): The key is wrong or revoked. Ask the user for a new key. Do not retry.
- `key_in_url` (400): You put the key in the URL. Resend with the Authorization header and tell the user to revoke that key.
- `invalid_filter` (400): Read the dataset's filters with GET /datasets/{slug}, fix the parameter and retry. Nothing was charged.
- `limit_reached` (403): Stop and tell the user: this key's spending limit (per request or per day) was reached. Ask for fewer records, or ask the user to raise the limit. Nothing was charged.
- `insufficient_balance` (402): Retry with a smaller limit, or ask the user to top up on the billing page. Nothing was charged.
- `invalid_request` (400): Fix the field named in the message and retry once. Nothing was charged or reserved.
- `quote_not_found` (404): Get a new quote with POST /quotes and use its id.
- `quote_expired` (410): Get a new quote with POST /quotes, show the user the price again, then start the job.
- `quote_used` (409): Each quote starts one job. Get a new quote for another collection.
- `idempotency_conflict` (409): Generate a new random Idempotency-Key for this collection. Never reuse a key for a different quote.
- `job_not_found` (404): Check the job_id. Jobs are only visible to the workspace that started them.
- `source_unavailable` (409): This source cannot be collected now. If the dataset is served_as records, read its saved records instead; otherwise tell the user.
- `collect_on_request` (409): This dataset has no saved records. Run a collection (POST /quotes, then POST /jobs) and read its results.
- `dataset_not_found` (404): List the slugs with GET /datasets and use one of them.
- `rate_limited` (429): Wait the seconds in the retry-after header, then retry once.
- `internal_error` (500): Wait a minute and retry once. If it fails again, stop and tell the user.

Full docs: https://app.menadatareport.com/docs · OpenAPI: https://app.menadatareport.com/openapi.json
