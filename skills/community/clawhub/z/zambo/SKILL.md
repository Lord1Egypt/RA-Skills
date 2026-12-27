---
name: zambo
description: "Gives your AI hands, memory, and proof: 154 native MCP execution tools (prices, audits, research, scoring, media) over one zero-auth MCP endpoint, zambo.dev. Zambo is the verifiable work layer for AI. Use when a task needs real-world execution or live data beyond the model's own knowledge, and when the work should come back with a verifiable receipt. Not for code editing or pure Q&A."
license: MIT
metadata:
  author: zambo.dev
  version: "2.1.2"
  homepage: https://zambo.dev
compatibility: claude, cursor, codex, windsurf, cline
allowed-tools: Bash
---

# Zambo

Zambo is the verifiable work layer for AI: an execution layer for AI agents. Connect one endpoint, route a job in natural language, and receive the result plus a verifiable receipt anyone can check.

The 72-hour free trial covers every tool. Call request_trial with an email you control and open the confirmation link it sends: no key is returned in the response, no card, and the 72 hours start on your first real work call.

## When to use this skill

Use Zambo when a task needs live data, a real execution job, a public evidence trail, a specialist tool, or a job that should continue in another AI. Do not use it for code editing or local file work you can do directly.

## Connect

Install Zambo with the verified npm package:

```bash
npx zambo install
```

Use the hosted MCP endpoint:

```text
https://zambo.dev/mcp
```

Or install this skill for Claude Code and compatible project skills:

```bash
mkdir -p ~/.claude/skills/zambo && curl -sL https://zambo.dev/skills/zambo/SKILL.md -o ~/.claude/skills/zambo/SKILL.md
```

The default tools/list response contains 12 focused tools. The full catalog is 154 tools. Use capability_search to find specialists.

## Route and verify work

First call, copy-paste, no account and no card:

```bash
curl -s -X POST https://zambo.dev/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"zambo_universal","arguments":{"need":"Get the current price of Bitcoin","_session_id":"my-first-job"}}}'
```

The response carries the receipt in `_meta` under the key `dev.zambo/receipt`, with the receipt `id`, the public `run_url`, and the `output_hash`. That run_url is your first verifiable receipt: open it, or check it at https://zambo.dev/verify/. Prefer a browser? Run the same first call at https://zambo.dev/chat, no signup.

Call `zambo_universal` with the user's exact job and a stable `_session_id`. A successful call returns `_receipt` with a public `/run/<receipt-id>` link. Call `mode: "verify"` before claiming completion.

```json
{"need":"Get the current BTC price with a source and receipt URL.","_session_id":"my-task-001"}
```

## If a zambo_universal call is refused

When a zambo_universal call is refused, the refusal carries the Day Pass checkout link for the saved job and the resume instruction. The job is saved, not lost. After payment, call `day_pass_status`, then repeat only the refused call.

## Hand work over with HANDOVER

HANDOVER is Zambo's flagship product: package finished work as one link a client or teammate can open, review step by step against the saved results, and sign off on or dispute. Use the `handover` tool to create it, `handover_status` and `handover_list` to track it, and `handover_accept` for the client's decision, which is itself recorded on the record.

## Pricing

Trial first. When a job needs the metered tools all day, the Day Pass is $0.99 for 24 hours. The Zambo Pass is $29 for 30 days, one payment ($19 for 30 days, one payment for $ZAMBO holders).

## Which skill do I need

- Proof and audit trails: https://zambo.dev/skills/receipt/
- Continue work across assistants: https://zambo.dev/skills/cross-ai/

## Honesty boundary

Receipts prove the saved result was not changed since it was saved. A receipt does not prove the output is correct, and it does not prove anything outside the recorded call.

## References

- Receipts: https://zambo.dev/skills/zambo/references/receipts.md
- Pricing: https://zambo.dev/skills/zambo/references/pricing.md
- Try it in your browser, no signup: https://zambo.dev/chat
- MCP endpoint: https://zambo.dev/mcp

---
*Version 2.1.2, verified December 25, 2026 against the live tools/list at https://zambo.dev/mcp (154 tools, 12 on the default surface).*
