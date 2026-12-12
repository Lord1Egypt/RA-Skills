---
name: oo-limrun
description: "Limrun (limrun.com). Use this skill for ANY Limrun request — reading, creating, updating, and deleting data. Whenever a task involves Limrun, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Limrun"
  author: "OOMOL"
  version: "1.0.0"
  services: ["limrun"]
  icon: "https://static.oomol.com/logo/third-party/limrun.svg"
---

# Limrun

Operate **Limrun** through your OOMOL-connected account. This skill calls the `limrun` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Limrun. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "limrun" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "limrun" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `create_access_token` — Mint a short-lived access token limited to the given permissions, for handing narrow access to another client, such as control of one instance. The token is returned once and cannot be read again. [write]
- `create_android_instance` — Create a cloud Android emulator. Pre-install APKs through spec.initialAssets. The instance is billed to the organization until it terminates, so set an inactivity or hard timeout, or delete it when done. [write]
- `create_gradle_instance` — Create a cloud Gradle build sandbox. The sandbox only provisions the remote builder; syncing sources and running Gradle is done with the lim CLI or SDK. The instance is billed to the organization until it terminates, so set an inactivity or hard timeout, or delete it when done. [write]
- `create_ios_instance` — Create a cloud iOS simulator. Pre-install simulator builds through spec.initialAssets. The instance is billed to the organization until it terminates, so set an inactivity or hard timeout, or delete it when done. [write]
- `create_macos_instance` — Create a cloud macOS virtual machine. macOS is enabled per organization, and creation fails with a message where it is not. The instance is billed to the organization until it terminates, so set an inactivity or hard timeout, or delete it when done. [write]
- `create_secret` — Create an empty secret container. Write its value afterwards with set_secret_value, then reference it from an instance's envFromSecret or fileFromSecret. A name already in use is refused. [write]
- `create_xcode_instance` — Create a cloud Xcode build sandbox. The sandbox only provisions the remote Mac; syncing sources and running xcodebuild is done with the lim CLI or SDK. The instance is billed to the organization until it terminates, so set an inactivity or hard timeout, or delete it when done. [write]
- `delete_android_instance` — Terminate a Android emulator and stop its billing. Unsaved state on it is lost. Deleting an instance that already ended succeeds. [destructive]
- `delete_asset` — Delete an asset and its stored file. Instances can no longer install it by name. [destructive]
- `delete_gradle_instance` — Terminate a Gradle build sandbox and stop its billing. Unsaved state on it is lost. Deleting an instance that already ended succeeds. [destructive]
- `delete_gradle_snapshot` — Delete one Gradle workspace snapshot. Instances created with its key afterwards start clean. [destructive]
- `delete_ios_instance` — Terminate a iOS simulator and stop its billing. Unsaved state on it is lost. Deleting an instance that already ended succeeds. [destructive]
- `delete_ios_snapshot` — Delete one iOS simulator snapshot. Instances created with its key afterwards start clean. [destructive]
- `delete_macos_instance` — Terminate a macOS virtual machine and stop its billing. Unsaved state on it is lost. Deleting an instance that already ended succeeds. [destructive]
- `delete_secret` — Delete a secret and every version of its value. Instances that reference it can no longer start with it. [destructive]
- `delete_xcode_instance` — Terminate a Xcode build sandbox and stop its billing. Unsaved state on it is lost. Deleting an instance that already ended succeeds. [destructive]
- `delete_xcode_snapshot` — Delete one Xcode workspace snapshot. Instances created with its key afterwards start clean. [destructive]
- `get_android_instance` — Get one Android emulator with its current state, endpoints and version tag. Use it to poll a new instance until it is ready.
- `get_asset` — Get one asset by ID, optionally with signed URLs to download or replace its file.
- `get_asset_upload_urls` — Get fresh signed URLs for replacing an asset's file and its icon, plus the MD5 of the file currently stored.
- `get_gradle_instance` — Get one Gradle build sandbox with its current state, endpoints and version tag. Use it to poll a new instance until it is ready.
- `get_gradle_instance_snapshot` — Read how a Gradle build sandbox's workspace snapshot is doing: which key was restored at start and whether the save at termination has been requested or published.
- `get_gradle_snapshot` — Get one Gradle workspace snapshot by key, with its size and when it was saved.
- `get_identity` — Show which organization the API key belongs to, the permissions it holds and when it expires. Use it to confirm the account before creating billable instances.
- `get_ios_instance` — Get one iOS simulator with its current state, endpoints and version tag. Use it to poll a new instance until it is ready.
- `get_ios_snapshot` — Get one iOS simulator snapshot by key, with its size and when it was saved.
- `get_macos_instance` — Get one macOS virtual machine with its current state, endpoints and version tag. Use it to poll a new instance until it is ready.
- `get_or_create_asset` — Register an asset name, or return the asset already registered under it, together with signed URLs. Send the file to signedUploadUrl with an HTTP PUT and Content-Type application/octet-stream; compare md5 first to skip an unchanged file. Use upload_asset instead to upload a file from a public URL. [write]
- `get_secret` — Get one secret's name, type, metadata and state by ID. The value is never returned.
- `get_usage_analytics` — Report the organization's usage over a period: instance counts, runtime and billed minutes, credits and cost, per platform and region, as a time series with totals. At least one time bound is required.
- `get_xcode_instance` — Get one Xcode build sandbox with its current state, endpoints and version tag. Use it to poll a new instance until it is ready.
- `get_xcode_snapshot` — Get one Xcode workspace snapshot by key, with its size and when it was saved.
- `list_android_instances` — List the organization's Android emulators, including terminated ones unless a state filter excludes them.
- `list_android_session_artifacts` — List what an Android emulator session recorded: screen recordings, app logs, input event logs and similar captures, each with a download link. Artifacts remain available after the instance terminates.
- `list_assets` — List the app archives, keychains and machine images in the organization's asset storage. Asset names are what instances take in spec.initialAssets.
- `list_gradle_build_logs` — List the Gradle builds a Gradle build sandbox recorded, with status, timing and a download link for each log. Records remain after the sandbox terminates.
- `list_gradle_instances` — List the organization's Gradle build sandboxes, including terminated ones unless a state filter excludes them.
- `list_gradle_snapshots` — List the organization's Gradle workspace snapshots. Each holds the saved workspace of a Gradle build sandbox and is restored by passing its key when creating an instance.
- `list_instance_usage` — Report usage instance by instance over a period: the runtime, billed minutes, credits, cost, platform, region and labels of every billed instance. At least one time bound is required.
- `list_ios_instances` — List the organization's iOS simulators, including terminated ones unless a state filter excludes them.
- `list_ios_session_artifacts` — List what an iOS simulator session recorded: screen recordings, app logs, input event logs and similar captures, each with a download link. Artifacts remain available after the instance terminates.
- `list_ios_snapshots` — List the organization's iOS simulator snapshots. Each holds installed apps, their data, the keychain and privacy permissions of a simulator and is restored by passing its key when creating an instance.
- `list_macos_instances` — List the organization's macOS virtual machines, including terminated ones unless a state filter excludes them.
- `list_secrets` — List the organization's secrets with their names, types and metadata. Values are never included.
- `list_xcode_bazel_build_logs` — List the Bazel invocations an Xcode build sandbox recorded, with status, timing and download links for each log and its metadata.
- `list_xcode_build_logs` — List the xcodebuild runs an Xcode build sandbox recorded, with status, timing and a download link for each log. Records remain after the sandbox terminates.
- `list_xcode_instances` — List the organization's Xcode build sandboxes, including terminated ones unless a state filter excludes them.
- `list_xcode_snapshots` — List the organization's Xcode workspace snapshots. Each holds the saved workspace of an Xcode build sandbox and is restored by passing its key when creating an instance.
- `revoke_access_token` — Revoke an access token before it expires, by the ID returned when it was minted. [destructive]
- `set_secret_value` — Write a new value to a secret, replacing the current one for instances created afterwards. The value goes straight to secret storage and cannot be read back through this provider. [write]
- `update_android_instance` — Change the labels or delegated permissions of a running Android emulator. Labels are replaced as a whole, so send every label that should remain. [write]
- `update_asset` — Edit an asset's descriptive details or time to live. The lookup name cannot be changed. [write]
- `update_gradle_instance` — Change the labels or delegated permissions of a running Gradle build sandbox. Labels are replaced as a whole, so send every label that should remain. [write]
- `update_ios_instance` — Change the labels or delegated permissions of a running iOS simulator. Labels are replaced as a whole, so send every label that should remain. [write]
- `update_macos_instance` — Change the labels or delegated permissions of a running macOS virtual machine. Labels are replaced as a whole, so send every label that should remain. [write]
- `update_secret` — Replace a secret's descriptive metadata. The value is not touched. [write]
- `update_xcode_instance` — Change the labels or delegated permissions of a running Xcode build sandbox. Labels are replaced as a whole, so send every label that should remain. [write]
- `upload_asset` — Upload a file from a public URL as an asset, registering the name when it is new and replacing the stored file when it exists. iOS apps must be a zip or tar.gz of a simulator .app folder; Android apps are APKs. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Limrun state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Limrun is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/limrun
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Limrun homepage: https://limrun.com
- API documentation: https://docs.limrun.com
