# SparkRay safety

## The API key

- Read the key from the `SPARKRAY_API_KEY` environment variable (or the user's secret manager).
  Never ask the user to paste it into the chat.
- Never print, echo or log it, and never write it into source files, config files that get
  committed, URLs, query strings, command-line arguments, prompts, test snapshots, error reports or
  commit messages. The request blocks in [api-workflows.md](api-workflows.md) pass it to `curl` on a
  file descriptor so it does not appear in the process list or shell history.
- If a key was exposed, tell the user to revoke it in the SparkRay Console and create a new one.
- A 403 means the key lacks a permission (`run_models`, `read_tasks`, `read_usage`, `read_balance`,
  `read_assets`, `manage_assets`, `purge_tasks`), not that money is missing. Name the permission.

## Spending money

The spend rules in [SKILL.md](../SKILL.md#spend-rules-non-negotiable) are mandatory. In short: a
free quote with a positive `amountUsd` and the user's explicit approval come before every create or
retry; the create carries `expectedCost` and an `Idempotency-Key`; a 409 price change stops
everything until the user approves the new quote; an unclear outcome is resolved with the same key
or a lookup, never by resubmitting. If any of this cannot be done, do not spend.

When the user asks for a real end-to-end test, run the smallest approved paid request the live
catalog offers, record every ID (idempotency key, task ID, request ID), and report what you observed.
Do not substitute a mock and call it verified.

## Private content and signed URLs

- Prompts, uploaded files, outputs and webhook bodies are the user's private content. Log IDs, not
  payloads.
- Upload URLs and download URLs are short-lived credentials. Use them immediately; never persist them
  in files, logs, commits, saved workflows or chat summaries. Never send the SparkRay key to the
  storage host behind them.
- A `webhookUrl` must be a public HTTPS URL. For a receiver on the user's machine, suggest a tunnel
  with a real certificate; never suggest working around the HTTPS requirement.

## Purge is permanent

`DELETE /v1/tasks/{taskId}/content` permanently removes a finished task's inputs and outputs. It is
not a cancel (SparkRay has no cancel; a started task runs to the end), and not a refund: the task's
billing record, model, state and timestamps stay. Before purging, confirm with the user as you would
for a payment, and make sure they saved any output they want. Afterwards `contentState` is `purged`.

## Webhooks

Every delivery carries these headers:

| Header | Content |
| --- | --- |
| `X-SparkRay-Event` | `task.succeeded`, `task.failed` or `webhook.test` |
| `X-SparkRay-Delivery` | Delivery ID; deduplicate on it |
| `X-SparkRay-Timestamp` | Unix seconds |
| `X-SparkRay-Signature` | `v1=<hex>` |
| `X-SparkRay-Previous-Signature` | `v1=<hex>`, only while the signing secret is being rotated |

The signature is `hex(HMAC-SHA256(secret, "<timestamp>.<raw request body>"))`. The secret is the
account's webhook signing key for a per-task `webhookUrl`, or the endpoint's own secret for a
registered endpoint; read it from an environment variable, never from code. To verify:

1. Use the **raw** request body bytes, before any JSON parsing.
2. Reject the delivery when the timestamp is more than 300 seconds away from now.
3. Compute the HMAC and compare in constant time against `X-SparkRay-Signature`, and also against
   `X-SparkRay-Previous-Signature` when present. Accept if either matches.
4. Only then parse the JSON. Answer 2xx fast and do the work afterwards.

```js
import { createHmac, timingSafeEqual } from "node:crypto";

// rawBody: Buffer of the exact request body. headers: lower-case header names.
export function verifySparkRayWebhook(rawBody, headers, secret, toleranceSeconds = 300) {
  const timestamp = headers["x-sparkray-timestamp"];
  if (typeof timestamp !== "string" || !/^\d+$/.test(timestamp)) return false;
  if (Math.abs(Date.now() / 1000 - Number(timestamp)) > toleranceSeconds) return false;
  const expected = Buffer.from(
    createHmac("sha256", secret).update(`${timestamp}.`).update(rawBody).digest("hex"),
  );
  return ["x-sparkray-signature", "x-sparkray-previous-signature"].some((name) => {
    const value = headers[name];
    if (typeof value !== "string" || !value.startsWith("v1=")) return false;
    const given = Buffer.from(value.slice(3));
    return given.length === expected.length && timingSafeEqual(given, expected);
  });
}
```

A webhook is a hint, not the record: after verifying, read `GET /v1/tasks/{taskId}` for the
authoritative state, cost and output. Failed deliveries may be sent again; redelivery never re-runs
or re-bills a task. Only the three events above exist; the charge is `cost` with `settled: true`.

## Out of scope

Payments, top-ups, account settings, key creation and permissions are handled by the user in the
SparkRay Console. Do not automate browser sessions or Console pages.
