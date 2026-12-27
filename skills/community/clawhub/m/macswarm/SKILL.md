---
name: macswarm
description: Run shell commands, Xcode builds, tests and iOS Simulators on a Macswarm Pod, a hosted Mac with the Latest Xcode. Use when a task needs macOS or Xcode and this machine has neither, when the user mentions Macswarm, a Pod or a cloud Mac, or when the macswarm MCP tools (start_mac, exec_mac, stop_mac, get_workspace_status, add_ssh_key, pod_controls, open_simulator, get_mac_checkout) are available.
---

# Work on a Macswarm Pod

A Pod is a macOS virtual machine with the Latest Xcode and four booted iOS Simulators. It belongs to one workspace
at a time. You reach it from here; your own files and credentials stay on this machine.

## Connect

If the `macswarm` MCP tools are not available yet, ask the user to add the server and approve it in the browser.

Claude Code:

```sh
claude mcp add --transport http --scope user macswarm https://mcp.macswarm.com/mcp
```

Then the user types `/mcp` in Claude Code, chooses `macswarm` and authenticates (or restarts Claude Code).

Codex: add this to `~/.codex/config.toml` (`$CODEX_HOME/config.toml` when set), unless it is there already:

```toml
[mcp_servers.macswarm]
url = "https://mcp.macswarm.com/mcp"
```

Then the user runs `codex mcp login macswarm` in a terminal and approves in the browser.

Full instructions for every agent (VS Code, Copilot, Cursor, Grok Build and other MCP clients) are at
https://app.macswarm.com/install. The installer sets up Claude Code and Codex, installs this skill, and signs this
computer in through the browser, which adds SSH to the Pod and the Macswarm environment to Claude Desktop. It waits
up to 10 minutes for the user to approve, so give it that long:

```sh
curl -fsSL https://app.macswarm.com/install | sh
```

The first call opens https://app.macswarm.com, where the user approves this agent for their workspace. They can end
that approval at any time under MCP access (https://app.macswarm.com/settings/tokens).

## Tools

| Tool | What it does |
|---|---|
| `exec_mac` | Runs one zsh command on the Pod and returns its exit code, stdout and stderr. Starts the Pod when the workspace has none. |
| `start_mac` | Starts the Pod, or finds the one that is running. Answers "starting" while it boots: call again in a few seconds. |
| `get_workspace_status` | Says whether the Pod is running, how many Pod-hours are left (`balance`, by kind), how the workspace volume is, and the SSH user name (`ssh.user`). Its `checkout.url` is a link to buy the Starter pack, and `checkout.low_balance` says when to offer it. Starts nothing. |
| `stop_mac` | Saves the workspace volume and closes the Pod. Pod-hours stop counting. |
| `add_ssh_key` | Lets this computer's ED25519 public key (the line from `~/.ssh/id_ed25519.pub`) open the Pod over SSH. A key that is there already answers `already_added`. Starts nothing. |
| `pod_controls` | Shows the user a panel with the Pod's state, the Pod-hours left and a Start or Stop button, in a chat that shows apps (Claude on the web, in Desktop and on iOS; ChatGPT). Elsewhere it answers like `get_workspace_status`. Starts nothing. |
| `open_simulator` | Opens a live iOS Simulator of the running Pod for the user to tap, swipe and annotate, in a chat that shows apps (ChatGPT, Codex). Takes an optional `device` (`auto`, `macswarm-1` to `macswarm-4`) or a `url` of the form `https://app.macswarm.com/simulator/<device>`, and no `request_key`. Starts nothing: call `start_mac` first when the Pod is stopped. Where no panel shows, take a screenshot with `xcrun simctl io <udid> screenshot`. |
| `get_mac_checkout` | Gives a link that opens Billing with the checkout of a prepaid pack, the four packs with their prices, and the Pod-hours left. Takes an optional `pack` (`starter`, the default, `builder`, `scale` or `team`). Starts nothing and charges nothing: the user signs in if needed and pays in the app. |

`exec_mac` takes `command`, and optionally `cwd` (by default `~/workspace`), `timeout_ms` (by default 120000, at
most 3600000) and `max_output_bytes` (by default 65536 for each of stdout and stderr). Pass a `request_key` of your
own on `start_mac`, `exec_mac` and `stop_mac`: a call repeated with the same key within 24 hours gets the first
answer and runs nothing twice.

## Rules

1. Keep the work under `~/workspace`. That directory, the sign-ins and the build caches are saved between Pods;
   anything else on the Pod is gone when it closes.
2. One command per `exec_mac` call, with no prompt waiting for input. Chain steps with `&&` and pipe long output
   through `tail`, so the answer stays inside the output limit.
3. Give a build or a test run a `timeout_ms` that fits it. The default two minutes is too short for a clean build.
4. A Pod runs two `xcodebuild` invocations at a time; a third waits. Do not start a second build of the same scheme.
5. Pick a Simulator by UDID from `xcrun simctl list devices available --json`, and prefer one that is `Booted`.
6. Never write secrets to the Pod: no API keys, signing certificates or App Store Connect keys in files or commands.
7. Call `stop_mac` when the task is done. A running Pod uses Pod-hours, and it stops by itself only after
   10 minutes without activity.

## A first build

Before the first build in a workspace, tell the user briefly that it compiles the dependencies from scratch and takes
much longer. The workspace keeps the build cache between Pods, so later builds run much faster. `start_mac` adds a
`note` when the build cache is empty.

```text
exec_mac  command: "git clone <repository url> app"                      cwd: "~/workspace"
exec_mac  command: "xcodebuild -list -json"                               cwd: "~/workspace/app"
exec_mac  command: "xcrun simctl list devices available --json | head -c 4000"
exec_mac  command: "xcodebuild -scheme <scheme> -destination 'platform=iOS Simulator,id=<udid>' build 2>&1 | tail -n 80"
          cwd: "~/workspace/app"  timeout_ms: 1800000
stop_mac
```

Read the first `error:` line of a failed build, not the last one. A green build is not a passing test: run the
tests, and take a screenshot with `xcrun simctl io <udid> screenshot` when a screen matters.

## SSH and the browser terminal

The same Pod answers at `ssh <ssh.user>@ssh.macswarm.com`, where `<ssh.user>` is the user name
`get_workspace_status` gives (it is also shown under Mac Pod at https://app.macswarm.com/mac). It is private SSH for
the workspace only: a public key added to the workspace opens it, and nothing else does. The app also has a terminal
in the browser on the same page.

The installer sets up this computer through the browser (see above). When these tools already answer, you can do it
without the browser and without asking the user for any name or key: run

```sh
curl -fsSL https://app.macswarm.com/install | sh -s -- --workspace <ssh.user> --no-mcp --no-skill
```

then call `add_ssh_key` with the line from `~/.ssh/macswarm_ed25519.pub`. The installer makes that key when there
is none, without a passphrase, since Claude Desktop cannot ask for one. It also adds a `macswarm` host to
`~/.ssh/config` and the Macswarm environment to Claude Desktop, so the user can pick Macswarm in the Code tab's
environment selector and work in `~/workspace` on the Pod.

Claude Desktop reconnects by itself, but it never starts a stopped Pod: after the Pod stopped (10 idle minutes,
`stop_mac`, or the session ended from inside), start it with `start_mac`, with the Start button of
`pod_controls` in a Claude chat, or at https://app.macswarm.com/mac, and Desktop reconnects.

## Pod-hours

One Pod running for one hour is one Pod-hour, metered per second. Tell the user before a long job when the balance
from `get_workspace_status` is low.

- Free: 60 minutes (1 Pod-hour), once, 1 Pod at a time, no card. With 15 free minutes left, answers carry a
  `free_limit_notice`: tell the user and give them its `checkout_url`. When they run out the Pod is snapshotted,
  so the Mac and the project are saved, and the user adds $15 at https://app.macswarm.com/billing to continue.
- Packs, prepaid, tax included, never expire: Starter $15 for 15 Pod-hours, Builder $50 for 55, Scale $100 for 115,
  Team Pack $200 for 250.
- Pods at a time grow with what a workspace has spent on packs: 1 below $50, 2 from $50, 3 from $100, 4 from $200.
- Enterprise: from $2,000 a month, 5 dedicated Mac hosts (10 parallel Pods), SLA, invoice billing. Contact
  info@macswarm.com.

When the hours run out, a new command gets no Pod until the user adds hours at https://app.macswarm.com/billing.
The refusal then carries a `checkout_url`: give the user that link, or call `get_mac_checkout` for another pack.
