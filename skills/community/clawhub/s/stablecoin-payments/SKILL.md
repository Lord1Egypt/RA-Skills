---
name: stablecoin-payments
description: Add stablecoin payments (USDC, USDT, EURC and more) to an app or website with MonetaPay, and test them without an account, a wallet or test coins. Use when someone wants to accept stablecoin or crypto payments, create stablecoin invoices or payment links, handle payment webhooks, or test a stablecoin checkout.
---

# Stablecoin payments with MonetaPay

The customer pays an invoice on a hosted checkout page. The money goes straight to the merchant's own wallet, and MonetaPay sends a signed webhook. MonetaPay takes 0% of sales. The customer pays the network fee.

## Steps

1. Find where the app creates orders and where it marks them paid.
2. Get a test key: `POST https://monetapay.to/api/v1/sandbox`, or `MonetaPay.test()` in JavaScript. No account needed. Test shops are deleted after 7 days.
3. On the server, create an invoice with the order's own id in `metadata`, then send the customer to its payment page.
4. Add the webhook and mark the order paid on `invoice.paid`.
5. Test it: create an invoice, call simulate-payment, and check that its status is `paid`. Test the webhook with `sampleWebhook` or a signed request.
6. Tell the person how to go live.

## Rules

- Keep the API key and webhook secret on the server, in environment variables. Never put them in a browser, a mobile app or the repository.
- Send amounts as strings, such as "25.00". Take the amount from the order on the server, never from the browser.
- Check the webhook signature on the raw body, before parsing the JSON.
- Mark an order paid only after a checked webhook, or after reading the invoice from the API. Never because the customer came back to the site.
- The same webhook can arrive twice. Skip orders that are already paid.
- When `test` is true in a webhook, no money moved. Never ship goods for it in production.

## JavaScript and TypeScript

`npm install monetapay` (Node 18 or later, no dependencies)

```js
// npm install monetapay
import { MonetaPay } from "monetapay";

// Testing: a new shop with its own key. Live: new MonetaPay({ apiKey: process.env.MONETAPAY_API_KEY })
const monetapay = await MonetaPay.test();

const invoice = await monetapay.invoices.create({
  amount: "25.00",
  currency: "USDC",
  metadata: { order_id: "1001" }, // comes back in the webhook
});
console.log(invoice.paymentUrl); // send your customer here

// Tests only: pay it without any coins
const paid = await monetapay.invoices.simulatePayment(invoice.id);
console.log(paid.status); // "paid"
```

Webhook:

```js
// npm install monetapay
import express from "express";
import { verifyWebhook } from "monetapay";

const app = express();

// express.raw() keeps the exact bytes we signed. Don't parse the JSON first.
app.post("/webhooks/monetapay", express.raw({ type: "application/json" }), async (req, res) => {
  let event;
  try {
    event = verifyWebhook({ body: req.body, headers: req.headers, secret: process.env.MONETAPAY_WEBHOOK_SECRET });
  } catch {
    return res.status(401).end();
  }

  if (event.event === "invoice.paid") {
    // event.test is true for test payments. Never ship goods for those.
    // The same event can arrive twice, so skip orders that are already paid.
    console.log(event.data.metadata?.order_id, "is paid");
  }
  res.sendStatus(200);
});

app.listen(3000);
```

## Python

```python
import os, requests

API = "https://monetapay.to/api/v1"
# Testing: get a key without an account. Live: set MONETAPAY_API_KEY to your own.
key = os.environ.get("MONETAPAY_API_KEY") or requests.post(f"{API}/sandbox").json()["api_key"]
headers = {"Authorization": f"Bearer {key}"}

invoice = requests.post(f"{API}/invoices", headers=headers, json={
    "amount": "25.00",
    "currency": "USDC",
    "metadata": {"order_id": "1001"},
}).json()
print(invoice["payment_url"])  # send your customer here

# Tests only: pay it without any coins
paid = requests.post(f"{API}/invoices/{invoice['id']}/simulate-payment", headers=headers).json()
print(paid["status"])  # paid
```

Webhook:

```python
import hashlib, hmac, os, time
from flask import Flask, request

app = Flask(__name__)

@app.post("/webhooks/monetapay")
def monetapay():
    timestamp = request.headers.get("X-Webhook-Timestamp", "")
    signed = timestamp.encode() + b"." + request.get_data()
    expected = hmac.new(os.environ["MONETAPAY_WEBHOOK_SECRET"].encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, request.headers.get("X-Webhook-Signature", "")):
        return "", 401
    if abs(time.time() * 1000 - int(timestamp)) > 5 * 60 * 1000:
        return "", 400

    event = request.get_json()
    if event["event"] == "invoice.paid":
        # event["test"] is true for test payments. Never ship goods for those.
        print(event["data"].get("metadata"), "is paid")
    return "", 200
```

## Any other language

```bash
# 1. Get a test key. No account needed.
curl -X POST https://monetapay.to/api/v1/sandbox

# 2. Create an invoice. Open payment_url to see the checkout.
curl -X POST https://monetapay.to/api/v1/invoices \
  -H "Authorization: Bearer $MONETAPAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"amount":"25.00","currency":"USDC","metadata":{"order_id":"1001"}}'

# 3. Pay it without any coins. Use the id from step 2.
curl -X POST https://monetapay.to/api/v1/invoices/$INVOICE_ID/simulate-payment \
  -H "Authorization: Bearer $MONETAPAY_API_KEY"

# 4. status is now "paid"
curl https://monetapay.to/api/v1/invoices/$INVOICE_ID \
  -H "Authorization: Bearer $MONETAPAY_API_KEY"
```

The webhook signature is in `X-Webhook-Signature`: the hex HMAC-SHA256 of the `X-Webhook-Timestamp` header, a dot and the raw body, with the webhook secret as the key. Refuse timestamps (in milliseconds) more than 5 minutes old.

## Go live

To take real payments: create a free account at https://monetapay.to, set the wallet you want to be paid into, press Go Live, make an API key in Settings, API, and use it in place of the test key. Nothing else in your code changes. simulate-payment refuses live invoices.

## More

- All docs in one file: https://monetapay.to/docs.md
- OpenAPI: https://monetapay.to/api/v1/openapi.json
- MCP server, streamable HTTP, no sign-in: https://monetapay.to/mcp
