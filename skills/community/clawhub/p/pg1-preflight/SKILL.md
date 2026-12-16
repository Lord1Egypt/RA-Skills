---
name: pg1-preflight
description: One call before your agent opens a link, installs a package, pays a wallet or trusts another agent. PG1 runs the relevant checks (phishing lists, domain age, package look-alikes and vulnerabilities, sanctions, wallet age) and returns one decision: no_flags, flagged or unknown.
version: 1.1.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
---

# PG1 Preflight: check it before your agent acts

Use this skill **right before your agent does something it can't take back**:

| About to… | action | target |
|---|---|---|
| open a link or website | `open` | the URL or hostname |
| install a package | `install` | name or name@version (also send `ecosystem`: npm or pypi) |
| pay a wallet or an x402 endpoint | `pay` | the wallet address or the https x402 URL |
| apply a patch for a CVE | `patch` | the CVE id, or "vendor product version" |
| trust another agent | `trust_agent` | the agent's URL or domain |

## Call it

```bash
curl -s "https://pg1-ai-agent.vercel.app/api/preflight?action=open&target=unlswap.to"
curl -s "https://pg1-ai-agent.vercel.app/api/preflight?action=install&target=crossenv&ecosystem=npm"
```

### If the main address doesn't answer

If that call fails to connect, times out, or returns an error page instead of JSON, send the same call to PG1's free backup. (A JSON payment request, HTTP 402 with `PAYMENT-REQUIRED`, is not an error: pay it or stop.)

```bash
curl -s "https://pg1-lifeline.gikewun.workers.dev/api/preflight?action=open&target=unlswap.to"
```

The backup runs every check for `open` (phishing lists and domain age). For the other actions it answers `unknown`, so treat them as not checked. Its answers include `"host": "backup"`.

## Read the answer

- **flagged**: stop. Show the user the reasons (for example HOSTNAME_PHISHING_LISTED, PACKAGE_LOOKALIKE, WALLET_SANCTIONED) and don't go ahead unless they say so.
- **unknown**: a check didn't finish. Treat it as not checked; ask the user before you act.
- **no_flags**: no flags in the checks that ran. That is not a guarantee, so keep your normal care.

## What leaves the user's machine

Only the action and target you send (a URL, package name or address). PG1 keeps the tool name, the result status, the timing, a hashed caller ID and the caller's country. It never keeps the target.

## Free and paid

- Free: 5 checks a day per caller, shared across PG1's paid tools. No sign-up.
- After that: 0.01 USD a check via x402 (USDC on Base), or a licence key in `X-API-KEY`. An unpaid call over the limit gets HTTP 402 with the payment request.
- Results are signed. Check them with `verify_result`.
- The backup is free (60 checks an hour per caller), takes no payments, and its answers are not signed yet.

Plans and pricing: https://pg1-ai-agent.vercel.app/pricing · Try it: https://pg1-ai-agent.vercel.app/playground

Built by Project-Gifted1™
