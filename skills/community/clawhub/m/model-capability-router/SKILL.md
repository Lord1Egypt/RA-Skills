---
name: model-capability-router
description: "Use before live skill and workflow regression tests or when choosing a model and thinking level for a task in OpenClaw. Compare available subscription routes or a GPT-only shortlist while preserving explicit choices."
---

# Model Capability Router for OpenClaw

Ask `/skill model-capability-router Which model would you use to review this PR?`
Add "GPT only" to limit the shortlist. The answer should name a model, a
supported thinking level and the reason it fits this task. Leave the session
and account unchanged unless the user asks to switch.

## Skill and workflow tests

For skill activation, routing and workflow regression tests, run deterministic checks first. If a live turn is needed, explicitly select GPT-6 Luna Medium for the test only, with no model fallback. Never inherit the main agent’s model or retry on Astra. If Luna cannot be pinned, stop the live test and report the gap. Verify the actual model before counting the result. Leave normal work and agent defaults unchanged.

For the OpenClaw CLI, use `--model openai/gpt-6-luna --thinking medium` on the test turn. Confirm that the gateway disables fallback for this selection before running. Check each attempt in the execution trace. This rule takes precedence over the general alternatives below.

## Defaults for unassigned work

Start with GPT-6.3 Astra Medium for conversation and coordination. Choose
GPT-6.1 Terra Medium for general workers and High for difficult fixes.
Keep Sol opt-in. Prefer standard speed unless the user requests priority.

For scheduled tasks, keep deterministic checks in scripts. Use Luna 6 Medium
for routine checks that need judgment and High for triage. Use Terra Medium
for memory extraction, Terra High for consolidation and Astra Medium for
strategic synthesis. Preserve existing job owners, schedules and accounts.
Check the actual result even when the scheduler reports success.

## Choose a route

1. Preserve the user's explicit model, provider, account, effort and specialist
   bindings. Keep the current session when its context and tools fit the work.
2. Check what this agent and channel can actually use. In chat, `/model status`
   shows the current selection, `/model list` shows choices and
   `/models <provider>` narrows them. Verify tools, thinking levels and billing
   on that route. If a check is unavailable, label the recommendation provisional.
   Test the capability the task depends on. A session that accepts images
   may still lack audio playback. If the required tool is missing, changing
   the model alone may leave the task blocked.
3. Among eligible routes, use the [subscription guide](references/openclaw-subscriptions.md)
   or the [GPT-only guide](references/gpt-only.md) to choose effort and model.
4. If the preferred choice is unavailable, explain the gap and offer a verified
   alternative on an approved route. A listing alone proves neither subscription
   coverage nor permission to spend. Keep a GPT-only request within GPT.

A recommendation doesn't start a child agent. For requested delegation, check
the child's actual runtime, allowed tools and assignment separately. Keep the
parent's selection intact.

For a requested change in this chat only, the user can send
`/model <provider/model> -s` and set a supported level with `/think <level>`.
Verify the result with `/model status`. A configured default and an active
session can differ. See [OpenClaw session controls](https://docs.openclaw.ai/tools/slash-commands).

Use the [cost and context notes](references/routing-20261212.md) for comparisons.
API prices do not measure a subscription allowance.
