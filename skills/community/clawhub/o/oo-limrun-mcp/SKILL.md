---
name: oo-limrun-mcp
description: "Limrun MCP (limrun.com). Use this skill for ANY Limrun MCP request — reading, creating, updating, and deleting data. Whenever a task involves Limrun MCP, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Limrun MCP"
  author: "OOMOL"
  version: "1.0.0"
  services: ["limrun_mcp"]
  icon: "https://static.oomol.com/logo/third-party/limrun_mcp.svg"
---

# Limrun MCP

Operate **Limrun MCP** through your OOMOL-connected account. This skill calls the `limrun_mcp` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Limrun MCP. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "limrun_mcp" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "limrun_mcp" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `android_open_url` — Open a web URL or deeplink on an Android emulator. An exp:// URL opens in Expo Go when it is installed. [write]
- `android_screenshot_and_element_tree` — Capture what an Android emulator shows right now: a screenshot and the UI hierarchy as XML, whose node attributes are what android_use selectors match. Call it before interacting.
- `android_use` — Run a list of UI steps on an Android emulator in order: taps, text entry, key presses, scrolling, element lookup and screen recording. Prefer selectors from the UI hierarchy over coordinates. It returns each step's result and a screenshot taken afterwards, so add a wait step when the screen needs time to settle. [write]
- `create_android_emulator` — Create a cloud Android emulator and wait until it is ready. It is billed until it terminates, so delete it when done. [write]
- `create_ios_simulator` — Create a cloud iOS simulator and wait until it is ready. It is billed until it terminates, so delete it when done. Apps to pre-install must be simulator builds: a zip or tar.gz of the .app folder. [write]
- `create_macos_instance` — Create a cloud macOS virtual machine and wait until it is ready. It is billed until it terminates, so delete it when done. macOS is enabled per organization, and creation fails with a message where it is not. [write]
- `delete_instance` — Terminate an iOS simulator, Android emulator or macOS virtual machine and stop its billing. Anything unsaved on it is lost. [destructive]
- `get_agent_skill` — Fetch a step-by-step procedure for a task these actions do not cover, such as building an app on a remote Xcode or Gradle sandbox, running Maestro or Detox tests, or minting scoped access tokens. The procedures use the lim CLI or the Limrun SDKs in the caller's own shell.
- `get_instance_status` — Get the lifecycle state of one instance, and the error message when it failed.
- `install_app` — Install an app from the organization's asset storage on a running instance. On iOS and macOS the app is also launched. Upload new builds with the limrun provider's upload_asset first. [write]
- `ios_app` — List the apps installed on an iOS simulator, or launch or terminate one by bundle ID. It does not install apps. [write]
- `ios_logs` — Fetch the most recent stdout and stderr lines of an app installed on an iOS simulator.
- `ios_open_url` — Open a URL on an iOS simulator: Safari for web pages, the owning app for deeplinks. The URL must be publicly reachable. An exp:// URL opens in Expo Go, which must have been installed when the simulator was created. [write]
- `ios_screenshot_and_element_tree` — Capture what an iOS simulator shows right now: a screenshot and the accessibility element tree as JSON, with each element's type, label, frame and tap coordinates. Call it before interacting; the tree may omit some visible elements.
- `ios_use` — Run a list of UI steps on an iOS simulator in order: taps, typing, key presses, scrolling, orientation, raw touch gestures, screen recording, StoreKit configuration cleanup and app data reset. Prefer selectors from the element tree over coordinates. It returns each step's result but no screenshot, so add a wait step when the screen needs time and then call ios_screenshot_and_element_tree. [destructive]
- `list_apps` — List the app assets available to install for a platform, including the shared Expo Go builds. The names are what the create actions take in apps and what install_app takes.
- `list_instances` — List the organization's running iOS simulators, Android emulators and macOS virtual machines with their states. Build sandboxes are not included.
- `macos_app` — List the apps on a macOS virtual machine, or launch or terminate one. It does not install apps. An app launched here has its stdout and stderr available through macos_logs. [write]
- `macos_logs` — Fetch the most recent log lines of an app on a macOS virtual machine: its stdout and stderr when macos_app launched it, and its unified log messages from the past hour.
- `macos_open_url` — Open a URL on a macOS virtual machine: Safari for web pages, the owning app for deeplinks. [write]
- `macos_run` — Run a shell command line on a macOS virtual machine as its logged-in user and return the exit code with stdout and stderr. It can change or delete anything on that machine, but cannot reach beyond it. Each output stream is cut to its last 30000 characters; start long-running servers in the background so the call returns. [destructive]
- `macos_screenshot` — Capture the screen of a macOS virtual machine. macOS exposes no element tree here, so read positions off the screenshot; its pixels are the coordinates macos_use takes.
- `macos_use` — Run a list of mouse and keyboard steps on a macOS virtual machine's screen in order: clicks, typing, shortcuts, scrolling, drags and screen recording. It returns each step's result and a screenshot taken afterwards, so add a wait step when the screen needs time to settle. [write]
- `stream_device` — Get a Limrun console link where a signed-in user can watch and control an iOS simulator or Android emulator live. macOS virtual machines have no live view; use macos_screenshot.

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Limrun MCP state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Limrun MCP is not connected, or the connection expired or lacks a scope. Connect once (auth type: OAuth2, API key) at:

  ```text
  https://console.oomol.com/connections/limrun_mcp
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Limrun MCP homepage: https://limrun.com
- API documentation: https://docs.limrun.com/agents/remote-mcp
