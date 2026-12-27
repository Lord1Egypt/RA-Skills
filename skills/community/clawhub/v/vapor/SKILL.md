---
name: vapor
description: Check which subscriptions Vapor can use on a Mac or Linux host, start Claude Code, Codex, or Antigravity, diagnose a quota stop, or inspect a Mission. Use when the person asks about the Vapor CLI or an agent session running through Vapor.
---

# Run a coding session through Vapor

Work on the machine that runs the session. Check the installed CLI and local service before proposing a change.

```sh
vapor --version
vapor daemon status
vapor harness status
```

Read the health line for the service and the number of ready harnesses. A harness is one subscription configured on this host. The service can be online with zero harnesses. A ready count alone cannot confirm that a provider will accept a sign-in.

If the CLI is missing or the service is offline, follow [host setup](https://vapor.town/docs/getting-started). Check whether the person runs the service in a terminal before recommending a service install.

## Find a subscription

Run `vapor harness ls` to match an ID to the requested provider. Use `vapor harness health` to check whether the pool’s fuel reserve is blocking Mission passes. Even with `missions admitted: yes`, a pass needs an eligible harness and model. Report the relevant status without copying private paths or login details.

If a sign-in is missing, ask the person to sign in with the provider on this host. When they want to register local sign-ins, run the import once and check the result.

```sh
vapor harness import
vapor harness status
```

If the import finds nothing, check which machine and operating system user run the service. To add another Claude Code or Codex subscription, use a separate profile as described in the [setup guide](https://vapor.town/docs/getting-started).

## Start one session

Choose the client the person requested. A default launch can approve a folder and ask the client to review permission prompts automatically. Check the [launch settings](https://vapor.town/docs/coding-agent-sandboxing-and-permissions) before starting work. Preserve any stricter settings the person uses.

For a supervised session, run one of these examples in an interactive terminal in the project directory. The first two flags leave folder approval to the person and turn off Vapor’s automatic permission review.

**Claude Code**

```sh
vapor claude --no-auto-approve --approvals off --permission-mode default
```

**Codex**

```sh
vapor codex --no-auto-approve --approvals off --sandbox workspace-write --ask-for-approval on-request
```

**Antigravity**

```sh
vapor agy --no-auto-approve --approvals off --sandbox
```

At a supported Claude Code, Codex, or Antigravity limit, Vapor can start a fresh session in the same pane if another eligible subscription is available. The [handoff](https://vapor.town/docs/in-place-rotation) can include recent messages and terminal output. Check whether the replacement started working before resending anything. In Antigravity, run `agy usage` in another terminal to compare the Gemini and Claude allowances. Check the [Opus retry conditions](https://vapor.town/docs/quota-errors-and-limit-troubleshooting#one-turn-on-opus) before sending another prompt.

## Investigate a stop

Check which provider, model, and time window the warning names. Compare the five-hour and weekly readings in `vapor tui`. If a provider displays 30% remaining, record 70% used for that meter.

A reset request can spend an earned reset. Before requesting one, confirm the harness ID and the person’s decision to use it. Follow the [reset guide](https://vapor.town/docs/reset-claiming) for that provider. If the person wants to know when the allowance returns, report the timer.

## Inspect a Mission

A Mission gives an agent a reason to return to a project. Run `vapor mission list` on the host. For a matching ID, read `vapor mission show <id>` and report the next condition for work to start. If the ID is missing, check the selected host. Leave the schedule and fuel allowance unchanged unless the person asks to change them.

## Look up a command

Use [the guide index](https://vapor.town/llms.txt) to find the relevant guide and compare it with the installed version. You can read a guide as Markdown.

```sh
curl -fsS -H 'Accept: text/markdown' https://vapor.town/docs/getting-started
```

For a measurement, start with the [calculators](https://vapor.town/tools). For a choice between approaches, use the [comparisons](https://vapor.town/compare).
