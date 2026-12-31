# Webhooks

`POST /webhooks/endpoints`, with the key only, registers an address: `url` (a public `https` address, unique in the account), `events` and an optional `description`. An account has up to 5 endpoints, and each one receives the events of all customers. The response carries `webhook_endpoint.secret` (`whsec_...`) only this once: store it as a secret. `GET /webhooks/endpoints` lists the endpoints and `available_events`, the events the account can subscribe to.

## Events

| Event | When |
|---|---|
| `integration_session.oauth_started` | The customer started authorizing a platform in a session. |
| `integration_session.oauth_saved` | An account was connected; `integration_uuid` is the new connection. |
| `integration_session.completed` | The customer finished the session. |
| `customer_integration.status_updated` | A connection changed status; `data.previous_attributes.status` has the previous one. |
| `customer_integration.deleted` | A connection was removed; `data.object` is the connection before removal. |
| `post.published`, `post.partially_published`, `post.failed` | A post finished publishing. |
| `metrics.completed`, `metrics.failed` | An async metrics request was answered or failed as a whole; `data.object` is the answer to the request, not a resource with a `GET`. |

Every delivery is a `POST` with the same envelope: `id` (`evt_...`, stable across resends), `object` (`event`), `type`, `api_version`, `created` (Unix time), `livemode` (`false` only on test sends) and `data.object`, the resource as its `GET` returns it.

## Verify every delivery

The `Connect-Signature` header is `t=<unix>,v1=<hex>`. During the 24 hours after a secret rotation it carries two `v1` values, one per secret.

1. Read the raw body bytes before any JSON parsing; a reformatted body never matches.
2. Compute `HMAC-SHA256` with the secret, exactly as returned (`whsec_` included), over `{t}.{raw body}`, as lowercase hex.
3. Compare it in constant time with each `v1`, and accept if one matches.
4. Reject a `t` more than 5 minutes away from your clock.

```ts
import { createHmac, timingSafeEqual } from "node:crypto";

export function verifyConnectSignature(rawBody: Buffer, header: string, secret: string, toleranceSeconds = 300): boolean {
  const pairs = header.split(",").map((part) => part.trim().split("="));
  const timestamp = pairs.find(([key]) => key === "t")?.[1] ?? "";
  if (!/^\d+$/.test(timestamp) || Math.abs(Date.now() / 1000 - Number(timestamp)) > toleranceSeconds) {
    return false;
  }
  const expected = createHmac("sha256", secret).update(`${timestamp}.`).update(rawBody).digest();
  return pairs
    .filter(([key, value]) => key === "v1" && /^[0-9a-f]{64}$/.test(value ?? ""))
    .some(([, value]) => timingSafeEqual(Buffer.from(value, "hex"), expected));
}
```

```python
import hashlib
import hmac
import time


def verify_connect_signature(raw_body: bytes, header: str, secret: str, tolerance_seconds: int = 300) -> bool:
    pairs = [part.strip().split("=", 1) for part in header.split(",") if "=" in part]
    timestamp = next((value for key, value in pairs if key == "t"), "")
    if not timestamp.isdigit() or abs(time.time() - int(timestamp)) > tolerance_seconds:
        return False
    expected = hmac.new(secret.encode(), f"{timestamp}.".encode() + raw_body, hashlib.sha256).hexdigest().encode()
    return any(key == "v1" and hmac.compare_digest(expected, value.encode()) for key, value in pairs)
```

## Answer fast, process later

- Answer 2xx within 10 seconds, and do the work afterwards, for example in a queue.
- Delivery is at least once and unordered: deduplicate by the event `id`.
- Any other answer, a redirect included, is a failure. Connect retries over about 3 days (after 5 min, 30 min, 2 h, 6 h, 12 h, 24 h and 24 h). An endpoint that fails for 72 hours straight is disabled (`disabled_reason: failures`), and a `410` disables it at once (`gone`). `PUT /webhooks/endpoints/{uuid}` with `active: true` turns it back on, but doesn't resend what was lost.

## Operate

- `POST /webhooks/endpoints/{uuid}/test` sends the latest event of the first subscribed type, with a new `id` and `livemode: false`, and returns what the address answered. Up to 10 tests per minute.
- `GET /webhooks/endpoints/{uuid}/deliveries` lists the 20 latest attempts, kept for 30 days. `POST /webhooks/endpoints/{uuid}/deliveries/{delivery}/redeliver` restarts a delivery that exhausted its attempts.
- `POST /webhooks/endpoints/{uuid}/rotate-secret` returns a new secret, and the previous one keeps working for 24 hours. Deploy the new secret within that window.
- `/webhook-subscriptions` is the deprecated format, without a body signature. Don't use it in new code.
