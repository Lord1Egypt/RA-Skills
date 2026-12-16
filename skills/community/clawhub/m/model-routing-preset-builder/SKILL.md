---
name: model-routing-preset-builder
description: "Use when the user explicitly asks for a reusable OpenClaw model policy. Compare the proposed choices with current agent and session settings before changing defaults."
user-invocable: true
disable-model-invocation: true
---

# Model Routing Preset Builder

Compare the effective settings first. If the requested roles already resolve
to the intended routes, report that and leave the configuration alone.
For an approved change, save the previous values and which keys were
inherited. Recheck the diff afterwards. A second pass should propose no
changes. Rollback must restore inheritance as well as explicit values.

Try `/skill model-routing-preset-builder Draft a policy for daily work and code review. Keep my current subscription and show the changes before applying them.`

For a single recommendation, use **Model Capability Router**. Use this builder
to turn a user's choices into a reusable policy. Drafting a policy leaves the
live Gateway, sessions, jobs and credentials unchanged.

## Start with the current agent

- Identify which agent, session or default the user means. Check `/model status`,
  `/model list` and `/models <provider>` in that context. Record the current
  provider, model, thinking level and any explicit overrides. Mark unavailable
  details unknown.
- Read the installed `model-capability-router` skill and its subscription guide,
  or its GPT-only guide when requested. Use the router's current task table.
  If missing, offer `openclaw skills install @theangrypit/model-capability-router`.
  Do not install it or invent a default as part of drafting.
- Check the exact billing route and available tools for each role. A visible
  model might require a separate API account. Keep the existing transport,
  identity, explicit selections and specialist bindings. Include a fallback
  only where the provider, data scope, order and cost are approved.

## Show the difference

Name the target agent and the source version used. Keep the requested scope
fixed. Do not introduce new tasks, forced delegation, polling or keepalives.

For each affected role, compare current and proposed model, effort, runtime,
subscription or paid route, fallback and reason. Distinguish the primary
agent from a supervised child. A child recommendation must never rewrite
the primary agent's default. Leave unsupported choices unresolved.

For a trial in one session, the user can send `/model <provider/model> -s`.
Agent and global changes have wider scope. Use `-a` or `-g` only with an
explicit request for that scope and the required authority. Keep the previous
settings for rollback. Never add a provider, token or paid fallback by implication.

After an authorized change, verify the active selection and test an isolated
session without a model override when permitted. Check the effective route,
thinking level and any fallback. Test a denied or exhausted credit path offline.
Report the policy diff, what actually changed and any checks still outstanding.

For a request that specifically targets Codex Pstack, use the
[separate Codex reference](references/codex-pstack.md). Its role presets
do not configure OpenClaw.
