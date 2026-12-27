---
name: pg1-preflight
description: "One call before your agent opens a link, installs a package, pays a wallet or trusts another agent. PG1 runs the relevant checks (phishing lists, domain age, package look-alikes and vulnerabilities, sanctions, wallet age) and returns one decision: no_flags, flagged or unknown."
version: 1.2.1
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

## Try it now

`crossenv` is a known look-alike of the npm package `cross-env`, so this comes back `flagged`:

```bash
curl -s "https://pg1-lifeline.gikewun.workers.dev/api/preflight?action=install&target=crossenv&ecosystem=npm"
```

You get back (shortened):

```json
{ "decision": "flagged", "action": "install", "target": "crossenv",
  "reasons": [ { "code": "PACKAGE_LOOKALIKE",
    "message": "Package name looks like the popular package \"cross-env\" (separator)." } ] }
```

Ask about `action=open&target=https://example.com/login` instead and you get `"decision": "no_flags", "reasons": []`.

## Call it

URL-encode the target. Free, no sign-up, no key.

```bash
curl -sG "https://pg1-lifeline.gikewun.workers.dev/api/preflight" --data-urlencode "action=open" --data-urlencode "target=https://example.com/login"
curl -sG "https://pg1-lifeline.gikewun.workers.dev/api/preflight" --data-urlencode "action=pay" --data-urlencode "target=0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045" --data-urlencode "chain=base"
curl -sG "https://pg1-lifeline.gikewun.workers.dev/api/preflight" --data-urlencode "action=patch" --data-urlencode "target=CVE-2021-44228"
curl -sG "https://pg1-lifeline.gikewun.workers.dev/api/preflight" --data-urlencode "action=trust_agent" --data-urlencode "target=https://pg1-lifeline.gikewun.workers.dev"
```

- `chain` is for paying a wallet: `base` (used if you leave it out), `ethereum`, `arbitrum`, `optimism`, `polygon` or `bsc`.
- `ecosystem` is required for `install`: `npm` or `pypi`. Anything else is refused with an error, so that package was not checked.

It is also the MCP tool `preflight_check` at `https://pg1-lifeline.gikewun.workers.dev/api/mcp`.

## Read the answer

Read `decision`:

- **flagged**: stop. Show the user the reasons (for example HOSTNAME_PHISHING_LISTED, PACKAGE_LOOKALIKE, WALLET_SANCTIONED) and don't go ahead unless they say so.
- **unknown**: a check didn't finish. Treat it as not checked and ask the user before you act.
- **no_flags**: no flags in the checks that ran. That is not a guarantee, so keep your normal care.

Decide on `decision`, not on a list of codes: new reason codes are added over time.

**Same three outcomes in every PG1 skill:** *stop* is `flagged`, `malicious` or `does_not_match`. *Ask the user* is `unknown`, `suspicious`, `review`, `not_evaluated`, any error, or no answer. *Carry on with normal care* is `no_flags`, `no_findings` or `matches_intent`.

## If it doesn't answer

An HTTP 400 means the request was wrong: read `message`, fix it and send it again. Give the call 15 seconds. If the call fails to connect, times out, or returns something that isn't JSON, send the same call to PG1's second address, `https://pg1-ai-agent.vercel.app/api/preflight`. That one gives 5 free checks a day, then answers HTTP 402 with a payment request: don't pay it unless the user agrees. If neither address answers, nothing was checked, so treat it as `unknown`.

## Two addresses, one service

Both are PG1's. Use `pg1-lifeline.gikewun.workers.dev` first: it is free, with no key. `pg1-ai-agent.vercel.app` is PG1's main site; use it only if the first one doesn't answer.

## What leaves the user's machine

Only the action and target you send (a URL, package name, wallet address, CVE id or agent address). To answer, PG1 looks the target up with outside sources, such as domain registries, npm or PyPI, vulnerability databases and blockchain nodes. It does not keep the target. The free address counts checks as daily totals only: tool, result, REST or MCP, and the general type of client (such as curl or browser). Never who you are, where you are or what you checked. The second address also records the tool name, the result, the timing, a hashed caller ID and the caller's country. **Don't send links that contain a password, token or other secret:** send only the hostname for those.

## Limits

- 60 calls an hour per caller for most checks. Over that, the check doesn't run and the answer is `unknown`.
- Every answer is signed (Ed25519). Public keys: `https://pg1-lifeline.gikewun.workers.dev/.well-known/pg1-signing-key`.
- Heavier use, plans and paid checks: https://pg1-ai-agent.vercel.app/pricing

## Who runs this

PG1 is built by Project-Gifted1 in Ireland. Code: https://github.com/Project-Gifted1/pg1-ai-agent. Questions or a wrong answer: https://github.com/Project-Gifted1/pg1-ai-agent/issues. Try it in your browser: https://huggingface.co/spaces/Project-Gifted1/pg1-preflight

**New in 1.2.0:** free first address with every action on it, and very large packages (such as `react`, `next` and `numpy`) are now checked by version.

Built by Project-Gifted1™
