# Metrics

## Discover what to request

`GET /metrics/{integration_slug}` takes the key only. The slug comes from `GET /integrations` or from the connection's `integration.slug`.

- Each item of `data` is a ready request item: `id`, `reference_key` (for example `fb_ads:spend`), `component` (the result format, such as `number_v1` or `datatable_v1`), `metrics` and `dimensions`. `references` carries a title and a description to show the user.
- `meta.setup` lists the other `metrics` and `dimensions` keys, with labels. Swap them into an item to request another value or breakdown.
- `language` translates `references` and labels; keys never change.
- The catalog is the same for every customer and stable for weeks. Fetch it once per platform and store it, never on each metric query. A 503 means it couldn't be read right now and nothing was cached: retry later.
- Never invent a `reference_key`. An account can have metrics restricted by contract: `POST /metrics/get-data` refuses them with 422 even though the catalog lists them.

## Read synchronously

`POST /metrics/get-data`, with the key and the customer token:

```json
{
  "customer_integration": "4addc0da-8583-4dbb-a0e9-c7e2e8470f50",
  "start": "2026-11-01",
  "end": "2026-11-30",
  "comparison_start": "2026-10-01",
  "comparison_end": "2026-10-31",
  "client_timezone": "America/Sao_Paulo",
  "metrics": [
    {
      "id": "c45d148c-0d07-4473-b7d7-f886c8b56884",
      "reference_key": "fb_ads:spend",
      "component": "number_v1",
      "metrics": ["spend"],
      "dimensions": []
    }
  ]
}
```

- `customer_integration` is the connection `uuid`, and it must belong to the token's customer. Dates are `YYYY-MM-DD`, with `start` on or before `end`. The comparison period is optional, but its two dates go together.
- Each `metrics[].id` must be a uuid: keep the catalog's or generate one per item. The response is `{"data": {"<id>": <result>}}`, and the shape of each result depends on its `component`.
- Up to 50 items per request, 15 on trial and free plans. Split larger reads into several requests.
- Trial and free plans read at most 62 days back: an older `start` answers `422 trial_history_limit`, and more than 15 items answer `422 trial_metrics_limit`.
- `422 integration_expired` means the connection expired: ask the customer to reconnect through a new session. `422 integration_revoked` means the connection was paused or the customer withdrew access. Never reactivate it on your own: set it back to `active` only when your product paused it and the customer still wants it connected. If the customer withdrew access, ask them to reconnect through a new session.
- 400 means the collection failed, and `message` is the only detail. Log it.
- The request stays open while Connect collects. For long periods or many metrics, read asynchronously.

## Read asynchronously

`POST /metrics/get-data-async` takes the same body and answers 200 at once with a `request_id`. The result arrives later as a webhook event at the account's webhook endpoints ([webhooks.md](webhooks.md)).

- Register an endpoint first, with `metrics.completed` and `metrics.failed` in `events`. With no active endpoint subscribed to `metrics.completed`, the call answers `422 metrics_webhook_not_configured`.
- `metrics.completed` carries in `data.object` the `request_id`, the `customer_integration`, the period and `metrics`: the map of results, as in `data` of the synchronous read. Match the event to the call by `request_id`.
- `metrics.failed` means the whole collection failed: there is no `metrics`, and `data.error` has `message` and `type`. Request again.
- The delivery is signed and retried like every other event: verify `Connect-Signature` and deduplicate by the event `id`.
- `metrics_webhook_url` is deprecated. Leave it out: if sent, it must be the URL of one of those endpoints, or the call answers `422 metrics_webhook_not_registered`.
- An event may never come when the platform does not answer. Keep a timeout of your own and request again.
