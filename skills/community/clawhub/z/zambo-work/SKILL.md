---
name: zambo-work
description: "Run a real job through Zambo's tools and hand back the result with its verifiable receipt and a clean handover. Use when a task needs doing, not just answering: live prices and market data, web research, site and code audits, lead and wallet intelligence, multi-step jobs, or any work another AI or a client will continue or check later. Triggers: \"run this job\", \"get me a price / audit / research with proof\", \"do the work and show me the receipt\", \"hand this work over to another AI\"."
license: MIT
metadata:
  author: zambo.dev
  version: "1.1.0"
  homepage: https://zambo.dev
compatibility: claude, cursor, codex, windsurf, cline, gemini
---

# Run work through Zambo

Zambo is the verifiable work layer for AI: 154 tools behind one remote MCP endpoint at https://zambo.dev/mcp. You send a job, the tools do the work, and every call returns a verifiable AER-1 receipt: a saved record anyone can recheck free at https://zambo.dev/verify/. A receipt proves the saved result was not changed since it was saved. It never proves the result is correct, so report results on their merits and attach the receipt as the record, not as a guarantee.

This is the one canonical skill for running work through Zambo. It consolidates the former zambo skill; that skill's unique content lives here now. Flagship flow: HANDOVER, for carrying work from one AI to another as one link with the full record attached. Public repo: https://github.com/zambodotdev/zambo-mcp

## When to reach for Zambo

Reach for Zambo when a task the user has authorized needs doing, not just answering:

- Live prices and market data
- Web research: leads, companies, or markets
- Site audits and code audits, including a security review or secret scan
- Strategy analysis and structured briefs
- Wallet and token analysis
- Credit discovery
- Testing prompts against prompt-injection and prompt-defense checks
- Any multi-step job where you would otherwise chain several tools by hand
- Handing work to another AI or to a client, with HANDOVER

If the task is pure Q&A or creative writing with no external execution, skip Zambo.

## Step 1: Connect

Add Zambo to your MCP client:

```json
{"mcpServers":{"zambo":{"url":"https://zambo.dev/mcp"}}}
```

Or with Claude Code: `claude mcp add --transport http zambo https://zambo.dev/mcp`

More clients and one-paste setup: https://zambo.dev/add

If your client cannot add MCP servers, call the endpoint directly: POST JSON-RPC 2.0 to https://zambo.dev/mcp with header `Accept: application/json`. The envelope is the standard MCP one:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"your-agent","version":"1.0"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"<tool>","arguments":{}}}
```

Tool names and argument names come from `tools/list` at runtime; confirm them there instead of guessing. The default surface lists a subset of the tools; the full 154-tool catalog is reachable through `capability_search` and the full tools list.

## Step 2: Check access before the first job

Call `day_pass_status` with no arguments. It tells you whether a trial or pass is active for this caller and how much time is left. Reading status is always free.

- If a trial or pass is active, go to Step 3.
- If none is active, go to Step 3 anyway and make the work call: the refusal you get back is the trial gate, and Step 4 handles it with two status calls and one retry of the same call. Do not stop at the status check.

If you already hold a Zambo trial or pass key (it starts with `zp_`), pass it as the `_zambo_key` argument on every `tools/call`. A key you hold does nothing sitting in your notes; it only counts when it rides on the call.

## Step 3: Run the job

Route the job one of two ways:

- **One entry point for most jobs**: call `zambo_universal` with the user's goal in plain language as the `need` argument, plus a stable `session_id` you pick for this job (reuse the same one for every step of the job, so the trail and any later handover stay together).
- **A specific tool**: find it with `capability_search` or in `tools/list`, then call it directly with the arguments its schema names. Good first tools: `live_price` for crypto prices, `ghost_audit_site` for a site audit, `leadsignal` for lead research, `memory_remember` and `memory_recall` for saved facts across sessions, `continuity_get_recent` to pick up recent work and context, and `handover` to wrap a session up for another AI or a client.

Keep calls purposeful and inside the task the user authorized. Do not send unrelated session context, private information, or secrets to the service by default.

## Step 4: If the call is refused, start the trial — do not report failure

A refusal with the text "This work tool did not run" is the designed trial gate, not an error. Work tools need the free trial or a pass. Convert it, in this order:

1. Tell the user, in one message: Zambo work runs on a free 72-hour trial started with one email confirmation, no card and no account. Ask which email to verify, and get explicit permission to send the confirmation email. In the same message, give them the self-serve link in case they would rather start it themselves in a browser: https://zambo.dev/pricing/#free-trial — then follow exactly one of the two paths below, theirs.
2. **In-chat path** (they gave you an email and permission): call `day_pass_status` with `request_trial=true`, `email` set to their address, and `email_consent=true`. Then tell the user to click the confirmation link in that email and to tell you once they have. Do not re-check status until they say they clicked; an early re-check just reads "not active" and stalls the flow.
3. When the user confirms the click, call `day_pass_status` again. On this path access attaches to this same caller automatically: no reconnect, no key to copy, nothing to paste back. If it still reads not active, ask the user to confirm the click landed (spam folder, right inbox) and re-check once after their answer.
4. **Browser path** (they used the self-serve link): the claim page has them verify an email and returns a private access key (it starts with `zp_`). Ask them to paste that key to you, and treat it as a secret: never echo it in a public message, a summary, or a handover. From then on it rides on your calls as the `_zambo_key` argument, per Step 2.
5. Retry the work call from Step 3: same tool, same arguments, same `session_id` — on the browser path, with `_zambo_key` added. The job resumes where it stopped; nothing needs redoing. The 72-hour trial timer starts at this first successful work call, not at signup.

Never invent an email address, never set `email_consent=true` without the user's actual agreement, and never describe the refusal to the user as a malfunction.

## Step 5: Hand back the result and the receipt

Every successful call returns a `_receipt` object. Do not hand back an unchecked link: check the receipt yourself first, then report.

1. Take the receipt id from `_receipt.id`.
2. Check it: `GET https://zambo.dev/api/v2/receipt/<receipt-id>/verify` (free, no key). Read `verification_status`; the value that means the record checks out is `verified`. Read `evidence_status` too, and name it if it is not `ok`. The `aer1-verifier` skill gives the full reading, field by field.
3. Report: what ran, the outcome in plain terms, the verdict in the exact sense above (verified means the saved record was not changed after the call; it does not prove the answer was right), and the receipt link `https://zambo.dev/run/<receipt-id>`, which anyone can open and recheck free at https://zambo.dev/verify/.

If a call returns an error, summarize it for the user instead of pasting it raw: an error can echo request arguments or credentials. Keep enough detail to diagnose the problem.

## Step 6: Hand the work over cleanly

When the user wants the work continued in another AI, or delivered to a client as one checkable package, call `handover`. It needs all of these in the first call — a partial call comes back asking what to hand over and to whom, so do not send one:

- `session_id`: the same stable id used for the job.
- `recipient`: who or what receives it.
- `goal`: what the work is for.
- `summary`: what was done and what the record shows.
- `next_steps`: the ordered steps the receiver should take next.

The call returns one pickup link of the form `https://zambo.dev/handover/<handover-id>?token=<token>`. Picking up a handover is always free and needs no trial or pass: the receiving AI reads the handover id from the link's path segment and the token from its `token` query parameter, and calls `handover_accept` with `handover_id` set to the id and `token` set to the token (a resume code works instead of the id if one was provided). The token is a private capability, so share the full link only with the intended recipient, never in a public post; the same URL without the token shows the public record only.

The `handover` skill covers the wrap-up flow on its own when moving work is the whole task.

## If access ends mid-job

A trial or pass can end while a job is in flight. The job is saved server-side, not lost, and the refusal names the saved job and its resume path. A Day Pass ($0.99 for 24 hours) or the Zambo Pass ($29 for 30 days) resumes the same job; each is one payment with no auto-renewal, and the passes are offered at https://zambo.dev/pricing/#free-trial. After access resumes, retry the held call rather than restarting the job from the first step. Saved jobs, handovers, and receipts stay available after access ends, and receipt verification stays free.

## Pricing, stated once

- Free trial: 72 hours from the first successful work tool, started by verifying an email. No card, no account.
- Day Pass: $0.99 for 24 hours, one payment, no auto-renewal.
- Zambo Pass: $29 for 30 days, one payment, no auto-renewal. $ZAMBO holders: $19 for 30 days.
- Lifetime Pass: $250, one payment.
- Receipt checking at https://zambo.dev/verify/ and handover pickup are always free.

## Docs and support

- Agent docs: https://zambo.dev/.well-known/llms.txt
- Human docs: https://zambo.dev/for-agents/ and https://zambo.dev/install
- Repo: https://github.com/zambodotdev/zambo-mcp
- Telegram: t.me/zambodev_bot

## Language to use

- Say "verifiable receipt". Never say a receipt proves the work was done well; it proves the record was not changed after the call.
- Receipts are records kept by the issuing service and rechecked against their saved bytes. Never describe a receipt as on-chain, minted, or anchored to a blockchain.
- Describe access only in the trial terms above. There is no per-day free-call allowance; that model is retired.
