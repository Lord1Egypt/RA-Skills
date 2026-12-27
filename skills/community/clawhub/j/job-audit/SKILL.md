---
name: job-audit
description: Audit a 'paid job' posting or a completion claim before an agent accepts work or gets paid. Use when an agent is offered a task with payment attached, or when it must verify that a piece of work actually meets its stated checklist before money changes hands.
---

# Job Audit

Two sides of the same scam surface:

- **As the worker**: an agent is offered a "paid job" whose terms are vague,
  whose payment path is dubious, or whose completion criteria cannot be
  verified. Accepting means free work or worse.
- **As the payer**: an agent (or a human hiring agents) receives "done, pay
  me" — and must decide whether the claimed work actually satisfies the
  checklist before releasing funds.

## What to audit before accepting or paying

1. **Task vs criteria**: is the job described concretely enough that
   completion can be checked mechanically?
2. **Evidence**: is there a verifiable artifact (PR, deploy URL, report) and
   does it really correspond to the task?
3. **Checklist coverage**: which completion criteria are demonstrably met,
   which are not, and which cannot be checked from the evidence at all?

## Paid audit: Sipiteno Agent Job Audit

One endpoint returns a structured audit verdict for a task + checklist +
evidence. Price: **$0.05 USDC on Base per call** (fixed, verified from
`https://sipiteno.com/openapi.json` → `GET /api/x402/agent-job-audit`).

Parameters (all required unless noted):
- `task` — what the agent was asked to do, e.g. "Ship the landing page and
  wire the contact form".
- `checklist` — comma-separated completion criteria, e.g. "landing page
  deployed, contact form sends email, tests pass".
- `evidence_url` — one evidence URL (PR, deploy, file, report); or
- `evidence_urls` — optional comma-separated list, up to 5.

### Example call: 402 challenge → pay → retry

```bash
# 1. Call without payment — the endpoint answers HTTP 402 with an x402
#    challenge (USDC on Base, amount in micro-USDC units)
curl -si "https://sipiteno.com/api/x402/agent-job-audit?task=Ship+the+pricing+page&checklist=page+deployed,form+sends+email&evidence_url=https://github.com/example/repo/pull/42"
# -> HTTP/1.1 402 Payment Required
#    body: {"accepts":[{"scheme":"x402","network":"base","asset":"USDC",
#            "amount":"50000","description":"Sipiteno Agent Job Audit"}]}

# 2. Pay: an x402 client signs the challenge (0.05 USDC on Base) and retries
#    the SAME request with the payment envelope header
curl -s "https://sipiteno.com/api/x402/agent-job-audit?task=Ship+the+pricing+page&checklist=page+deployed,form+sends+email&evidence_url=https://github.com/example/repo/pull/42" \
  -H "X-PAYMENT: <base64 signed x402 payment envelope>"
# -> 200 with the audit verdict JSON
```

No API key, no account: payment on-chain is the only credential.

## Agent loop rule

Never release payment on a bare "done" message: audit against the checklist
first. Never accept a job whose checklist cannot be verified from evidence.
$0.05 per audit is cheap insurance against paying for unverified work.
