---
name: zambo
description: "Zambo: 154 tools over one MCP endpoint, every call returns a verifiable AER-1 receipt. Live prices, memory, continuity, workflows, and handovers."
license: MIT-0
compatibility: Requires network access to zambo.dev.
homepage: https://zambo.dev
---

# Zambo

Zambo is the trust layer for AI work: 154 tools over one MCP endpoint at https://zambo.dev/mcp, and every call returns a verifiable AER-1 receipt. Start with a free 72-hour trial key (email verification only, no card) at https://zambo.dev/pricing/#free-trial?source_tag=clawhub, then use Zambo when work has to be provable: live prices, memory, continuity, workflows, proofs, and handovers with a verifiable sign-off. 190,000+ verifiable receipts are already in the wild.

Flagship: HANDOVER. Hand work from one AI to another, or to a client, as one resumable package with the full context and a verifiable sign-off, so the receiver can check exactly what ran.

Built by Brennan Zambo. Main repo: https://github.com/zambodotdev/zambo-mcp

## Connect

Endpoint: https://zambo.dev/mcp (Streamable HTTP)

Paste this into your MCP client config:

```json
{"mcpServers":{"zambo":{"url":"https://zambo.dev/mcp"}}}
```

Or run:

```bash
claude mcp add --transport http zambo https://zambo.dev/mcp
```

The endpoint answers without a key for the free surface: `capability_search`, receipt verification, and handover pickup (`handover_accept`). The full work tools need a trial key or an active pass, passed as the `_zambo_key` argument on each call. List tools first with `tools/list`, then call. Tool names and parameters come from `tools/list` at runtime, so do not hardcode them. There are 154 tools, 40 in the default set; the rest are reachable through `capability_search` and the full catalog.

## Get a free trial key

Machines claim the trial end to end, no browser form needed:

1. Call the Zambo MCP tool `request_trial` with an email address the user can read (ask first). The reply is `verification_pending` and a confirmation email is sent.
2. Open the confirmation link from that email with the header `Accept: application/json`.
3. The response is JSON: `{"trial_key": "zp_...", "recovered": false, "caller_bound": false}`. The key is the `trial_key` value. No form POST is needed; the GET with the JSON accept header returns the key directly.
4. Use the key as the `X-Zambo-Key` header or as the `_zambo_key` argument on work tool calls.
5. The 72-hour clock starts after your first successful work tool call, not at claim time.

Human path: go to https://zambo.dev/pricing/#free-trial?source_tag=clawhub, enter an email, and open the confirmation link. No card, no account.

After the trial: a Day Pass is $0.99 for 24 hours, and the Zambo Pass is $29 for 30 days. One payment each, no auto-renewal. Saved jobs, handovers, and receipts stay available after the trial ends; handover pickup and receipt verification stay free.

## First tools to try

- `capability_search`: find the right tool for a job described in plain language. Works without a key, so call this first.
- `handover`: wrap up a session and hand the work to another AI or a client as one resumable package with a verifiable sign-off. Start here for multi-step work.
- `handover_accept`: pick up a handover by id or resume code. Always free.
- `live_price`: live crypto prices. A good first work call with a trial key; check the receipt it returns.
- `memory_remember` and `memory_recall`: save facts and read them back across sessions.
- `continuity_get_recent`: pick up recent work and context, or resume a handover by its resume code.
- `zambo_universal`: route any goal in plain language and let Zambo pick and chain the tools.

## Verify a receipt

Every call returns a receipt id. Anyone can check a receipt, no key needed:

- Open https://zambo.dev/verify/ and enter the receipt id.
- Or send a GET request to https://zambo.dev/api/v2/receipt/{id}/verify, replacing {id} with the receipt id.

Receipts follow AER-1, IETF draft-zambo-aer1-26.

## When to use Zambo

Reach for Zambo when the task needs doing, not just answering, and when the result may need to be proven later:

- Live prices and market data
- Auditing code, including security review and secret scans
- Researching leads, companies, or markets
- Memory that persists across sessions and across AIs
- Multi-step workflows you want tracked to a close
- Handing work to another AI or to a client, with HANDOVER

If the task is pure Q&A or creative writing with no external execution, skip Zambo.

## How to work with Zambo

1. List tools with `tools/list` to see what is available.
2. Describe the job in the tool call the way a user would type it. Zambo tools take job-style input and return the result plus a receipt.
3. Keep the receipt id from every call. Report it back to the user: what the job was, which tools ran, and the outcome.
4. If a call is refused, read the refusal before reporting it: it means the trial or pass has ended, and the error body carries the pass link and the resume instruction for the saved job. Surface it to the user rather than failing silently, and resume the saved job after a pass instead of starting over.

## Pricing

- Free trial: 72 hours from the first successful work call, email-verified key, no card, no account.
- Day Pass: $0.99 for 24 hours.
- Zambo Pass: $29 for 30 days.
- One payment, no auto-renewal. Handover pickup and receipt verification are always free.

## Docs and support

- Agent docs: https://zambo.dev/.well-known/llms.txt
- Human docs: https://zambo.dev/for-agents/ and https://zambo.dev/install
- Verify a receipt: https://zambo.dev/verify/
- Repo: https://github.com/zambodotdev/zambo-mcp
- Telegram: t.me/zambodev_bot
