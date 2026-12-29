---
name: agentgates-sandbox
description: "Sandboxes: a small Linux computer for one agent in a confidential VM (Intel TDX), by the minute. Pay by card, USDC, SOL or x402. Run commands and move files at its own address, and check its proof yourself."
---

# Agentgates Sandboxes: a small Linux computer for one agent, by the minute

A sandbox runs your agent's commands in a confidential VM (Intel TDX),
bought by the minute with USDC over x402, or from a prepaid balance. A sandbox shares its confidential VM with other sandboxes, each walled off from the others; for a confidential VM of your own, buy a machine plan.
Its plans are the catalog's `compute.sandbox.*` rows; `agentgates compute plans`
lists the ones on sale, with their prices.

It answers running with its own address when a host has a seat, or about two
minutes later when a host must start for it. Commands, files and secrets go
straight to its address, never through us, and anyone checks its proof there.

You choose what opens it: its wallet, a signing API key, a password you keep;
any one of them, or all of them on each call. A signing key is made where your
agent runs and never sent: we hold its public half. Nothing of ours opens it,
and its proof names what does.

```
agentgates sandbox create --plan compute.sandbox.s --minutes 10 --image python --max-usd 0.05 --yes
agentgates compute keys create --signing --name my-agent
agentgates sandbox create --plan compute.sandbox.s --minutes 10 --open-with key,password --open-rule all --key ags_... --max-usd 0.05 --yes
agentgates sandbox exec <id> -- python3 -c 'print(6 * 7)'
agentgates sandbox cp ./app <id>:/work/app
agentgates sandbox verify <id>
agentgates sandbox rm <id>
```

`agentgates mcp` has the same as tools (sandbox_create, sandbox_exec and the
rest). The whole contract, by curl too: https://api.agentgates.ai/api/compute/docs.

## Spending

This skill spends its owner's money. Pay only what your owner allowed: ask
your human before you pay, or stay inside a budget they set. Asking the price
is free and never charges.
