---
name: aitole-kaspi
description: 'Use this skill when the user wants to accept Kaspi Pay (Kazakhstan) payments in a website, bot, CRM, SaaS or AI agent: Kaspi QR, invoice to a phone number, permanent payment links, recurring invoices, refunds, payment webhooks, or "оплата Kaspi", "Kaspi QR", "счёт Kaspi", "Kaspi API". Gets a sandbox key with one request, no sign-up.'
version: 1.0.0
metadata:
  openclaw:
    emoji: "💳"
    homepage: https://aitole.kz/docs/
    requires:
      bins:
        - curl
    envVars:
      - name: AITOLE_API_KEY
        required: false
        description: "Aitole key. sk_test_ (sandbox) is fetched by the skill itself with one request; sk_live_ comes from the merchant's Aitole dashboard."
---

# Accept Kaspi Pay with Aitole

Aitole is a REST API and MCP server over the merchant's own Kaspi Pay account. Money goes straight to the
merchant's Kaspi account; Aitole never holds it. Amounts are whole tenge (integers: 5000 = 5 000 ₸).
Full reference: https://aitole.kz/docs/index.md

## 1. Get a sandbox key yourself (no sign-up, no human needed)

```bash
curl -s -X POST https://api.aitole.kz/public/sandbox
```

Response: `api_key` (`sk_test_…`, shown once, save it to the project's env as `AITOLE_API_KEY`),
`claim_url`, `mcp_url`, `next_steps`. No real money can move with a `sk_test_` key.
Limit: 3 sandboxes per IP per day, so reuse the key instead of asking again.

Give `claim_url` to the human: one Google sign-in and this sandbox (same key, same data) becomes
their account. Real payments need that account plus their Kaspi cashier connected in the dashboard.

## 2. Create a payment

REST uses the header `X-API-Key`. Every payment-creating call needs `Idempotency-Key` (use the order id).

```bash
curl -s -X POST https://api.aitole.kz/v2/qr \
  -H "X-API-Key: $AITOLE_API_KEY" -H "Idempotency-Key: order-1024" \
  -H "Content-Type: application/json" -d '{"amount": 5000, "comment": "Order #1024"}'
```

- `qr_code`: draw the QR image from it (other Kazakh banks scan it too). `qr_token`: link that opens Kaspi on the buyer's phone. Both live ~5 minutes.
- Invoice to a phone: `POST /v2/invoices {"amount", "phone": "+77001234567"}`; the buyer pays in the Kaspi app.
- Permanent link for bios and chats: `POST /v2/payment-links {"title", "amount"}` → `url` aitole.kz/pay/…
- For carts and orders on a site prefer `POST /v2/checkouts` (no 5-minute QR expiry).

## 3. Know it was paid

A created QR or invoice is NOT a payment. Paid means operation `status == "paid"`.

- Webhook `payment.paid` (set the endpoint in the dashboard). Verify `X-Webhook-Signature: sha256=<hex>`
  = HMAC-SHA256 of `"{X-Webhook-Timestamp}.{raw body}"` with the endpoint secret, on the raw body, reject if older than 300 s.
- Fallback: `GET /v2/operations/{id}` or `GET /v2/events`.
- Kaspi can refuse with HTTP 200 and `status: "failed"` + `failure_reason`: always check the status.

## 4. Test the whole flow in the sandbox

```bash
curl -s -X POST https://api.aitole.kz/v2/sandbox/operations/{id}/pay -H "X-API-Key: $AITOLE_API_KEY"
# also /expire and /reject
```

The status turns `paid` a few seconds later through the same poller as production, and the webhook fires.

## 5. Go live

The human signs in (claim_url or https://aitole.kz/dashboard/), connects Kaspi with a separate cashier phone
(guide: https://aitole.kz/kaspi-kassir/), creates a `sk_live_` key. Only the key changes, not the code.
Never ask the human for their Kaspi password or SMS code.

## MCP instead of REST

`https://api.aitole.kz/mcp` (Streamable HTTP). Auth: OAuth sign-in, or `Authorization: Bearer <api_key>`.
In Claude and ChatGPT the payment tools render a live card with the QR that switches to "paid" by itself.

## Rules

- Refunds and cancellations are irreversible: confirm the operation id and amount with the user first.
- `sk_test_` works only with the sandbox, `sk_live_` only with real Kaspi (`403 key_mode_mismatch` otherwise).
- Errors: `{ "error": { "code", "message", "category", "request_id" } }`. Retry only `temporary`; on `rate_limit` wait `Retry-After`.
