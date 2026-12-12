---
name: harmony-pilot-plugin-dev
description: Scaffold, compose, version, and offline-test external Harmony Pilot business action plugins using plugins init, Action API v1, ctx.call, ctx.interact, and moyu_harmony_pilot.testing. Use when authoring or upgrading external HarmonyOS NEXT automation plugins. Excludes live single-device inspection and interactive control.
license: MIT
compatibility: Requires Python 3.11+ and the harmony-pilot package (import namespace moyu_harmony_pilot). Offline contract tests require zero physical HarmonyOS device or network access.
metadata:
  author: MoyuFamily
  version: "0.2.2"
  repository: https://github.com/MoyuFamily/moyu-harmony-pilot
  package: harmony-pilot
---

# Harmony Pilot Plugin Development

Keep application-specific business workflows inside standalone external plugin packages maintained outside the core `MoyuFamily/moyu-harmony-pilot` repository.

## Package naming and boundaries

- Declare the Python distribution dependency against `harmony-pilot` (the published package name).
- Import public APIs from `moyu_harmony_pilot` (for example `moyu_harmony_pilot.actions` and `moyu_harmony_pilot.testing`).
- Register action classes under the `[project.entry-points."moyu_harmony_pilot.actions"]` group to stay compatible with Action API v1 discovery.
- Keep tests 100% offline with synthetic or manually reviewed redacted fixtures. Never commit real device serials, tokens, screenshots, or unreviewed raw layouts.

## End-to-end authoring workflow

1. Scaffold an independent plugin project (or copy `examples/plugin-template` from a source checkout).

```bash
harmony-pilot plugins init ../team-pilot --namespace team --json
cd ../team-pilot
python -m pip install --no-deps -e .
```

2. Inspect the installed host contract with `harmony-pilot schema --json` (`action_contract` section).
3. Replace the sample actions with your namespace-scoped plugins, keeping `inspect()` and `confirm()` read-only and performing final mutations in `submit()` after durable ledger reservation.
4. Validate discovery, schemas, and offline contracts.

```bash
harmony-pilot plugins describe team.battery_check --json
harmony-pilot plugins validate team.battery_check --params-json '{"minimum_battery":20}' --json
harmony-pilot plugins validate team.demo_toggle --params-json '{"enabled":true}' --idempotency-key dev-check --json
python -m tests
```

5. Before Pull Bridge deployment, authorize the parent action and every child action per device and check the private configuration offline.

```bash
harmony-pilot serve --config PRIVATE_CONFIG --check --json
```

## Key contract rules

- Version minimums: declare `min_pilot_version="0.2.0.dev0"` for `ctx.interact()`, `"0.2.0rc1"` for `IdempotentAction.prepare`, and at least `"0.2.1.dev0"` (stable `"0.2.1"`) for `ctx.call(...)`, with matching `[project].dependencies`.
- Payload bounds: parameters and individual ledger JSON payloads must stay within 16 KiB; direct structured results in `ActionOutcome.data` must stay within 1 MiB of normalized JSON and are never persisted to the ledger.
- Existing Action API v1 plugins remain compatible with `0.2.2`. Existing plugins upgrading to `harmony-pilot>=0.2.2` switch only their package dependency name while retaining `moyu_harmony_pilot` imports and entry-point group.

## References

- Action composition (`ctx.call`), `ctx.interact()`, `prepare`/`submit` stages, recursive parent reservation, `ActionOutcome.data`, SMS preparation, and remote authorization rules live in [references/composition-and-idempotency.md](references/composition-and-idempotency.md).
- Offline test helpers (`moyu_harmony_pilot.testing`), redacted fixture capture, `MockBroker`, and Bridge receipt pruning live in [references/offline-testing.md](references/offline-testing.md).
