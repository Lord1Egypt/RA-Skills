# Delegate when the task warrants it

Execution always has one [coordinator](execute.md). Resolve the `orchestrate` role with `delegate` and `scope: "orchestrate"`. Three or more disjoint runnable tasks can raise the model tier to Ultra. For smaller plans it uses the normal coordination tier. Delegate implementation, microplanning, and validation only when their thresholds justify it.

Pass the runtime catalog as `capabilities`: the raw object that T3 `orchestrator_capabilities` returns. A new delegated claim needs it: without it, or with a provider or model entry the CLI cannot read, `next` fails with `invalid_request`, a dotted `field` such as `capabilities.providers[0].canRunChildTask`, and `expected_shape`, and claims nothing. Send it unchanged; a two-provider result has this minimum shape, and any other fields T3 adds may stay:

```json
{"providers": [
  {"providerInstanceId": "claudeAgent", "canRunChildTask": true,
   "models": [{"id": "claude-sonnet-5-5", "options": [{"id": "effort", "values": ["low", "medium", "high"]}]}]},
  {"providerInstanceId": "codex", "canRunChildTask": true,
   "models": [{"id": "gpt-6.2-sol", "options": [{"id": "reasoningEffort", "values": ["low", "medium", "high"]}]}]}
]}
```

The CLI skips providers with `canRunChildTask: false`, even when `available` lists them, reads efforts from the model option named `effort`, `reasoningEffort`, `reasoning`, `reasoning_effort`, `thought_level`, or `variant`, and returns that option as `native_option: {"id", "value"}` for the `delegate_task` target. A model without an effort option accepts any effort and has no `native_option`. Other runtimes send `available: [{"provider":"…","model":"…","efforts":["low","medium","high","xhigh"]}]`, with an optional native `option` ID. `orchestrator_capabilities` lists a short set of models per provider, so a configured model it omits is not routable. Add such a model through `available` in the same call; the CLI merges both catalogs, and for a route both list, T3's efforts and option win.

Use the same route IDs across clients. An OpenCode route uses provider `opencode` and the full OpenCode model ID, such as `openai/gpt-6-luna-fast` or `opencode-go/grok-4.7`. Native Codex and Claude Code use `codex` and `claudeAgent` with the exact model ID. Keep unrelated provider routes distinct even when their model names are similar.

## Thresholds

| Condition | Decision |
| --- | --- |
| Tool unavailable, or up to three files that depend on current context | Implement inline |
| At least two unlocked tasks with disjoint declared write paths | One implementer per task in parallel |
| Estimated reading exceeds 40% of available context | Single implementer |
| Task crosses a hard threshold or uses EDD | Add independent validation |
| More than eight checklist items or uncertain internal steps | Add microplanning |

Include estimates in the task's `delegation` object as `context_percent`, `context_bound`, `unknown_steps`, `hard`, `modules`, and `new_agentic_edd` where applicable. Use `roles: {"implement":{"tier":"standard","effort":"medium"}}` to set preferences for roles the router permits. Ultra still follows its eligibility and budget rules. Before starting parallel work, verify all write paths, include generated paths, and avoid overlapping changes.

## Model pools and ultra

Delegation needs no configuration. For each tier that `~/.config/quantum-planning/models.json` does not set, or with no file at all, the CLI derives a default policy from the runtime catalog for each role it resolves: `primary` is the first launchable, undeferred model that runs at the role's effort (by default `fast` at `low`, `standard` at `medium`, `deep` at `high`, `ultra` at `xhigh`; a task's `roles` preference sets another), preferring one that supports that exact level, and `fallback` is the first such model on another provider when the catalog has one. A model the role must not use, such as an implementer's model for a validator, never counts, so the pools move to the next eligible model instead of emptying. A claim routed this way returns `model_policy: "defaults"` and a `model_policy_note`; `delegate` marks each role's `policy` the same way.

To override, set any of the four tiers in `models.json`. Each tier has ordered `primary` and `fallback` arrays of `{"provider":"…","model":"…","effort":"xhigh"}`. `version` is optional and defaults to 1. This map is valid; replace the IDs with routes from the runtime catalog:

```json
{
  "version": 1,
  "tiers": {
    "fast": {"primary": [{"provider": "claudeAgent", "model": "claude-sonnet-5-5"}], "fallback": [{"provider": "codex", "model": "gpt-6.2-sol"}]},
    "standard": {"primary": [{"provider": "claudeAgent", "model": "claude-sonnet-5-5"}], "fallback": []},
    "deep": {"primary": [{"provider": "claudeAgent", "model": "claude-opus-5-5"}], "fallback": []},
    "ultra": {"primary": [{"provider": "claudeAgent", "model": "claude-opus-5-5"}], "fallback": []}
  }
}
```

A configured tier whose entries the supplied capabilities cannot launch (a provider the catalog does not list, a model it omits, an effort above what the parent allows, or every entry deferred or excluded) has no route by default: `next` with `delegated: true` fails with `no_route`, claims nothing, and its `hint` names `allow_catalog_fallback`. A map that lists its providers thereby restricts delegation to them. Set `"allow_catalog_fallback": true` at the top level of `models.json` to route such a tier on its default policy instead. The claim then returns `model_policy: "defaults-fallback"` and a `model_policy_note` that names the tier, its configured routes, and the effort; `delegate` marks the role's `policy` and `policy_note` the same way. A launchable configured entry always wins, and the fallback never applies to an invalid map.

An invalid map, or a tier no catalog model can run, makes `next` with `delegated: true` fail with `no_route` and claim nothing. The error returns `models_path` and a `template`: the default policy written out, fallbacks included, so saving it unchanged routes as the defaults do for a role that excludes no model. A `delegate` call with an invalid map falls back inline with the same fields. The `orchestrate` status reports the map as `models_json`: `valid`, `missing` (defaults apply), or `invalid`. Inline execution is always the fallback.

Fallback entries use different provider instance IDs from the primary pool by default. Set `allow_shared_provider: true` on a tier to allow distinct models from the same provider in both pools. A configured effort is exact. The router skips that entry if the runtime cannot apply it. An empty or unavailable pool routes inline.

Ultra is eligible for orchestration of three or more disjoint runnable tasks, microplanning and implementation with at least two hard signals or a design crossing at least three modules, final gated SDD validation, and design of the dataset and graders for a new agentic EDD unit. The standard budget is two ultra role assignments per plan. Record a higher total with `delegate`, `action: "authorize_ultra"`, and `slots` only after the user approves that budget.

1. Implementers need no separate call. `next` with `delegated: true` and `capabilities` resolves the `implement` role, reserves an eligible ultra slot, and returns `route` with the ordered `candidates`. An ultra route lists the deep pool after the ultra candidates, the same fallback an ineligible task gets. `delegate` with `role: "implement"` previews the same route: an explicit implementer request skips the thresholds, which only recommend delegation. It fails with `no_route` and claims nothing when no configured model is launchable.
2. For other roles, preview `delegate` with the task ID or `scope: "orchestrate"` or `scope: "final-validation"`, then resolve again with the exact `role` immediately before launch. For a validator, pass the implementer's provider and model as `implementer` if it ran inline.
3. When a launch fails, call `delegate` with `action: "launch-failed"`, the same task or scope, `role` (default `implement`), `candidate` (the `route` object you launched), `launch_id` for a claimed task, and `failure`: `quota` (deferred two hours by default), `rate_limit` (15 minutes), or `other` (15 minutes). Send `retry_after_seconds` when the provider gives a reset time. The response carries the next `route`, or null when no candidate remains. For a claimed task it also advances the claim to its next stored candidate that is not disabled in the last catalog sent, deferred, or the validator's model, and returns a new `launch_id` and `brief` with `dispatch: true`, or `dispatch: false` once no candidate remains. Only the current, untracked launch fails over: a stale, mismatched, or tracked report is refused before anything is deferred ([Execute a plan](execute.md), step 5). Reporting the same failure twice changes nothing. Deferrals apply across local plans for that exact route and expire automatically.
4. A delegated task that completes records the route of the launch that completed it as its actual implementer. Record the other roles, and an implementer that ran outside its launch's route, with `action: "record"`, the same scope or task, role, and `actual: {"provider":"…","model":"…","effort":"…"}`. An implementer record for a delegated claim also names the `launch_id` that ran; one naming a launch that failed over or belongs to a requeued attempt fails with `stale_launch` and writes nothing. Completion keeps a record only when it names the completing launch; otherwise the completing launch's route and `launch_id` replace it. Other records speak for the attempt they were made in, or the next one while no claim runs. If every candidate is unavailable, record `actual: {}` with the reason and continue inline. A validator never runs on a model that implemented the task: neither the recorded one nor any launched for the current attempt.
