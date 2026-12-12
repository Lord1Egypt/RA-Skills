---
name: harmony-pilot
description: Default read-only inspection and authorized operation of HarmonyOS NEXT (5/6+, API 12+) devices via the harmony-pilot CLI, optional local MCP tools, or Python drivers. Use for device diagnostics, compact UI snapshots, screenshots, OCR, app deployment, trusted action plugins, wireless connection checks, or explicitly authorized local interaction. Excludes Android/ADB devices and external plugin authoring.
license: MIT
compatibility: Requires Python 3.11+, macOS or Linux host, the harmony-pilot package, and official HarmonyOS or OpenHarmony hdc 3.x installed separately. Optional extras cover vision, vision-macos, vision-rapidocr, and mcp.
metadata:
  author: MoyuFamily
  version: "0.2.2"
  repository: https://github.com/MoyuFamily/moyu-harmony-pilot
  package: harmony-pilot
---

# Harmony Pilot

Default to read-only inspection on HarmonyOS NEXT (5/6+, API 12+) devices using official `hdc 3.x` and `uitest` toolchains.

## Safety and authorization

- Stay read-only until the user explicitly authorizes a mutation, `--local-lab` interaction, package deployment, file export, screen recording, or SMS read.
- Keep remote access fail-closed. Never bypass CAPTCHAs, verification challenges, lockscreen PINs, payment confirmations, or permission prompts.
- Stop and hand control to the user whenever `sensitive_signals` or `human_required` appears.
- Keep screenshots, OCR text, layout dumps, HTML inspection artifacts, execution reports, SMS bodies, and `devices.local.*` mappings local and uncommitted.
- Keep official `hdc` externally supplied. Never bundle or redistribute Huawei proprietary binaries.

## Preflight and installation

1. Check for the CLI via `harmony-pilot --version` (or `.venv/bin/harmony-pilot --version` in a source checkout).
2. When absent, install the published Python 3.11+ package `harmony-pilot` with zero mandatory third-party dependencies.

```bash
# Ephemeral run or isolated CLI install (PyPI package: harmony-pilot)
uvx harmony-pilot schema --json
pipx install harmony-pilot

# Optional extras when needed
python -m pip install 'harmony-pilot[vision]'
python -m pip install 'harmony-pilot[vision-macos]'      # macOS Vision OCR
python -m pip install 'harmony-pilot[vision-rapidocr]'   # Cross-platform RapidOCR
python -m pip install 'harmony-pilot[mcp]'               # Optional local stdio MCP server
```

If working from a checkout of `MoyuFamily/moyu-harmony-pilot`, install editable with `uv pip install --python .venv/bin/python -e .`.

3. Verify official `hdc 3.x` via `hdc -v`. HarmonyOS 5/6+ requires `hdc 3.x` (OpenHarmony 4.x `hdc_std` is incompatible). If missing, ask the user to install HarmonyOS Command Line Tools, DevEco Studio, or OpenHarmony Public SDK `toolchains` (see `docs/device-setup.md` in the repository), then run `harmony-pilot doctor --json`.

## Observe and diagnose

Discover the exact installed contract with `harmony-pilot schema --json` and connected devices or aliases with `harmony-pilot devices --json`. A single online authorized device runs read-only commands without `devices.local.yaml`. Prefer a local `0600` alias file and `--device <alias>` when multiple devices are attached or pinned aliases are configured.

```bash
harmony-pilot schema --json
harmony-pilot devices --json
harmony-pilot doctor --json
harmony-pilot dump-ui --compact --json
harmony-pilot screenshot --out .state/screen.png --json
```

With `--json`, `stdout` contains a single JSON envelope and logs go to `stderr`. Always check the exit code alongside `ok`, `error.code`, and `error.hint`. Compact snapshots return deterministic `@eN` references, `layout_hash`, and `sensitive_signals`.

## Execute actions

Pilot bundles internal plugins for generic operations (`device.*`, `ui.inspect`, `app.install/uninstall`, `sms.open/read`, `files.query/export`, `record.start/status/stop`) and discovers separately installed external business plugins. Inspect `source` (`internal` or `external`), `result_schema`, `private_content`, `lock_device`, and `local_only` before calling an action.

```bash
harmony-pilot plugins list --json
harmony-pilot plugins describe device.health --json
harmony-pilot plugins validate device.health --params-json '{}' --json
harmony-pilot run --device harmony-01 --action device.health --params-json '{}' --json
```

`plugins validate` checks parameters offline by importing trusted plugin code without touching a device or remote allowlists. Add `--idempotency-key` for mutating actions. Use `run --dry-run` when online device selection also requires verification.

For authorized side effects, keep a stable `--idempotency-key` and shared `--state-dir` across retries. `already_done` confirms prior completion. When a submission returns `unknown`, halt retries immediately, keep the original key intact, and follow the reconciliation flow in [references/apps-and-ledger.md](references/apps-and-ledger.md).

## Local interactive work

Keep every interaction strictly inside the user-authorized task.

- CLI runs `harmony-pilot interact SUBCOMMAND --local-lab` with a fresh budget per invocation. Scroll search observes internally before each swipe.
- MCP `--local-lab` adds interactive tools under a fixed session budget. Start with `lab_observe`, pass its `layout_hash` on the next step, and inspect the returned snapshot and `changed` feedback before proceeding.
- Re-observe on stale hashes or uncertain outcomes. Report exhausted budgets with the last known state and remaining work.
- Compact snapshots normalize whitespace and can truncate text. Verify exact entered characters through an unambiguous readable field or human confirmation. If the input field cannot be uniquely rebound after entry, report the step as unconfirmed without resubmitting it.

## Exit codes

| Code | Meaning |
| :--- | :--- |
| `0` | Success, including `already_done` |
| `1` | Execution failure or uncertain state (inspect `error.code` before retrying) |
| `2` | Invalid parameters, configuration, or missing optional dependency |
| `3` | Device offline or unauthorized |
| `4` | Human intervention required (`human_required`) |
| `5` | Hardware thermal protection triggered (cool the device first) |
| `6` | Device busy or lock conflict (wait for the active operation) |

## References

Read only the reference matching the current task.

- SoM annotations, local OCR, file export, screen recording, SMS privacy rules, and local HTML/JSON reports live in [references/observation-and-media.md](references/observation-and-media.md).
- Package deployment (`apps install`), idempotency ledger reconciliation, and Bridge `receipts prune` live in [references/apps-and-ledger.md](references/apps-and-ledger.md).
- Local Python driver APIs (`WirelessHdcManager` and `HarmonyDevice.start_app` URI/parameter launches) live in [references/python-drivers.md](references/python-drivers.md).
- Optional local stdio MCP server setup (`harmony-pilot-mcp`) lives in [references/mcp-setup.md](references/mcp-setup.md).
- For authoring and offline-testing external business action plugins, use the sibling `harmony-pilot-plugin-dev` skill when available.
