---
name: sato-agent
description: Check whether Sato Agent supports a requested operation on each chain. Use for wallet-free setup, chain comparisons and x402 compatibility questions before choosing a network.
version: 1.0.2
metadata: {"openclaw":{"requires":{"bins":["node","sato-agent"]},"homepage":"https://github.com/satohubai/sato-agent"}}
---

# Sato Agent

Use this skill to check the capabilities of the installed Sato Agent release. It contains instructions only. The user installs the [Node program](https://github.com/satohubai/sato-agent/blob/v0.8.0/README.md#quickstart) separately. No wallet or account is needed for this lookup.

1. Run `sato-agent chains --json`. If the executable is missing, provide the setup link. If the command fails or the result is incomplete, report what is missing. Do not install anything on the user's behalf.
2. Read `sato_agent.version`. Match the requested network against `chains[].chain`. In that row, use `capabilities[operation].supported` for each requested operation. Keep `swap`, `payment_links` and `x402` separate. For a bridge check `bridge_from` on the source and `bridge_to` on the destination.
3. Return a short comparison with the installed version. Use the reason in a negative result when present. If a row or capability is absent, say "unknown". Link to the [coverage table](https://github.com/satohubai/sato-agent/blob/v0.8.0/docs/coverage.md) when it matches the installed version. A supported operation describes kit coverage. It does not establish a live quote, available route or permission to act.

Someone might ask “Can an agent swap and pay an x402 API on both Base and BNB Chain?”

For the linked release, the table shows swaps on both networks and x402 on Base. BNB Chain supports payment links separately. Read the installed output on every run.

Use only the lookup above. Do not set up a wallet, request a key, change settings, sign or spend.
