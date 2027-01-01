<!-- Hidden on purpose: VIN Watchlist is not on in production yet, so these calls return 404. When it is on, remove the gate here and in SKILL.md, then follow integrations/README.md in mono. -->

# VIN Watchlist

**Gate:** use this file only when the `CARSXE_ENABLE_WATCHLIST` environment variable is exactly `1`. Otherwise stop: do not call these endpoints and do not offer them.

Monitor VINs and get signed webhooks for recall and US retail-value changes. The account must be on credit billing.

| Intent | Endpoint | Method | Parameters |
| --- | --- | --- | --- |
| List monitored VINs | `/v1/watchlist` | GET | optional `limit`, `cursor` |
| Add or update VINs | `/v1/watchlist/register` | POST | JSON `vins`, `events`, `webhook_url`; optional `value_alert`, `metadata` |
| **Destructive:** remove VINs | `/v1/watchlist/unregister` | DELETE | JSON `vins` |
| Fleet summary | `/v1/watchlist/dashboard` | GET | none |
| Send a test event | `/v1/watchlist/test` | POST | JSON `vin` |
| List events and deliveries | `/v1/watchlist/events` | GET | optional `limit`, `cursor` |

## List, dashboard, and events

```
GET https://api.carsxe.com/v1/watchlist?key=$CARSXE_KEY&source=openclaw[&limit={LIMIT}][&cursor={CURSOR}]
GET https://api.carsxe.com/v1/watchlist/dashboard?key=$CARSXE_KEY&source=openclaw
GET https://api.carsxe.com/v1/watchlist/events?key=$CARSXE_KEY&source=openclaw[&limit={LIMIT}][&cursor={CURSOR}]
```

`limit` is 1 to 250, default 100. For the next page, send `next_cursor` as `cursor` until it is `null`.

## Register

```
POST https://api.carsxe.com/v1/watchlist/register?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"vins":["..."],"events":["recall_new","recall_remedy_available","value_shift"],"webhook_url":"https://...","value_alert":{"interval_days":7,"threshold_percent":8,"comparison_days":30},"metadata":{}}
```

- `vins`: 1 to 25
- `events`: at least one of `recall_new`, `recall_remedy_available`, `value_shift`
- `webhook_url`: a public HTTPS URL on port 443 that the user gave you. Never make one up
- `value_alert`: only for `value_shift`. `interval_days` 1–30, `threshold_percent` 0.01–100, `comparison_days` 1–90 and at least `interval_days`
- `metadata`: a JSON object, up to 4,096 bytes

Registering a VIN again replaces its events and metadata. Changing the URL creates a new secret. With `value_shift`, each scheduled check uses Market Value usage for each VIN, so tell the user before you register.

Give the user the `webhook_secret` of each VIN to store safely. They need it to verify webhooks.

## Unregister (destructive)

**This removes the VINs from the watchlist and cancels their pending webhooks.** Always confirm first:

1. List the exact VINs that will be removed.
2. Ask the user to confirm, and wait for a clear yes in their next message. The first request to remove them is not a confirmation.
3. Send the request only after that, with only those VINs. If the user does not confirm, do nothing.

```
DELETE https://api.carsxe.com/v1/watchlist/unregister?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"vins":["..."]}
```

Send 1 to 25 VINs in the JSON body, not in the URL. Report `removed`. VINs that are not on the watchlist are ignored.

## Test

```
POST https://api.carsxe.com/v1/watchlist/test?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"vin":"..."}
```

Queues a signed test event for a registered VIN, at most one per minute. HTTP 202 means queued. Find its `event_id` in the events list to see the delivery status.

## Errors

- 403: this key or account cannot use Watchlist
- 404: Watchlist is not available, or (test only) the VIN is not registered
- 409: an account or service limit was reached
- 422: a VIN could not be identified. No VIN in the request was changed
- 429: wait for the `Retry-After` header
