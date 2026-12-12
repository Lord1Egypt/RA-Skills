# Composition, Idempotency, Private Results, and Authorization

Read this reference when implementing `IdempotentAction`, `ctx.interact()`, `ctx.call(...)`, private results, or SMS/file/recording child invocations.

## `ctx.interact()` and `prepare` / `submit` lifecycle

- Use `ctx.interact()` inside Runner stages so guarded UI steps reuse the active device lock and execution budget.
- Minimum `min_pilot_version` values are `"0.2.0.dev0"` for `ctx.interact()` and `"0.2.0rc1"` for `IdempotentAction.prepare`, paired with matching `[project].dependencies`.
- Normal completion of `prepare()` updates the persisted baseline. `submit()` performs the final mutation after its durable SQLite reservation.
- `inspection_metrics_schema` describes `inspect` and `prepare` baselines, while final successful receipts must satisfy `metrics_schema.required`.
- Preserve ordinary `human_required` and `failed` preparation outcomes whenever no child action has submitted.

## Composing plugins with `ctx.call`

```python
outcome = ctx.call(action_id, params=None, *, idempotency_key=None, timeout=None)
```

- Requires Pilot `>=0.2.1.dev0` (stable `0.2.1`), matching `min_pilot_version`, and matching package dependency.
- Shares the active device lock and total execution budget, returns `ActionOutcome`, and propagates failure states up to nesting depth 8.
- Mutating child actions require a stable request-derived `idempotency_key` and may run only during a parent `prepare` or `submit` stage.
- When the first mutating child reaches reservation, Pilot recursively reserves parent and ancestor requests as `submitting`, then reserves and submits the child under each action's own ledger record.
- Child inspection rejection and existing `already_done` records leave parent reservations untouched.
- Early ancestor reservation guards the composition once a child submits before the parent completes. Any subsequent parent failure, cancellation, crash, or child uncertainty preserves `unknown` and blocks replay, even if plugin code catches the exception.
- Ordinary preparation failures prior to any child submission keep standard retry semantics.
- On `unknown`, reconcile the child first using its original action ID, idempotency key, and parameters, then verify the parent and follow `ledger resolve` for human resolution.

## Structured private results (`ActionOutcome.data`)

- Read private or structured direct results from `ActionOutcome.data` (bounded to 1 MiB of normalized JSON). Parameters and individual ledger JSON payloads are bounded to 16 KiB.
- Default `to_dict()` emits the safe redacted receipt. Local CLI and explicitly authorized private MCP entry points call `to_dict(include_data=True)`.
- Keep SMS bodies exclusively inside `ActionOutcome.data`. Keep summaries, metrics, logs, and ledgers free of private content.
- Recommended SMS preparation pattern inside an authorized plugin:
  1. Call `ctx.call("sms.open", ..., idempotency_key=<request-derived-key>)`.
  2. Read `ctx.call("sms.read", {"limit": 1}).data`.
  3. Switch back to the target business app and observe again before proceeding.
  4. Hand verification-code entry forms and other sensitive steps to the human user.

## Entry-point authorization matrix

- Remote authorization checks every parent action and every child action individually.
- **MCP SMS child calls** require `--enable-sms`, `--allow-action sms.read`, the parent action allowlist entry, and `--allow-action sms.open` when navigation is used.
- **Pull Bridge** rejects all `private_content` plugins, including child calls.
- **File and recording plugins** (`files.query/export`, `record.start/status/stop`) are `local_only` with `side_effect=readonly` (device reads with host-side files and sessions). Invoke them with their declared action parameters. MCP's dedicated local recording tools require `--enable-recording`.
- Recording sessions can run concurrently with business actions. Interrupted recording stops retain the session for `record.status` inspection and a follow-up stop call.
