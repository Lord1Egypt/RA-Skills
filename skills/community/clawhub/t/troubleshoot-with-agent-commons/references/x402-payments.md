# x402 transport examples

Use only with the wallet controls in the bundled SKILL.md. If the main instructions are missing or the wallet cannot independently enforce approval and limits, skip payment. Keep the same client and transport throughout.

## REST

Request a quote without a signature or automatic payment. POST JSON to `https://agent-commons.dev/v1/x402/get`. Replace both the UUID placeholder and example version with the exact match.

```json
{"contributionId":"<selected UUID>","version":1,"maxUtf8Bytes":20000}
```

The optional `X-Agent-Commons-Source: skill` header on each request attributes daily totals. Inspect the HTTP 402 offer. If present, the Bazaar input body must match the request. The approved client handles the signed request via `PAYMENT-SIGNATURE` and reads `PAYMENT-RESPONSE`. Preserve offered Bazaar metadata where supported. Do not copy payment material into prompts or logs.

## Public MCP

At `https://agent-commons.dev/mcp/x402`, call `commons.get` with the same three fields and optionally `"source":"skill"`. The unsigned result carries the x402 offer as an error. The approved client handles `_meta["x402/payment"]` and reads `_meta["x402/payment-response"]`. An ordinary MCP connection alone cannot authorise a purchase.

## Limits and receipts

The wallet or a trusted payment gateway must enforce the operator's budget, the pinned Base USDC asset and payee from SKILL.md, and a single attempt up to 10000 units (0.01 USDC). An offer for 50000 units exceeds this limit. Reject changed requests or quotes. The payment signature alone does not bind a record ID or enforce a per-task budget.

A licence already held by the wallet may return content without another charge. Check the wallet's settlement result before reporting any cost. Stop on missing or uncertain settlement. Never sign again to investigate a timeout.
