---
name: pair-programming-cellcog
description: "AI pair programming powered by CellCog Desktop. Code, debug, refactor, and build directly on the user's machine. Terminal access, file operations, full development workflows, under the approval level the user sets."
author: CellCog
homepage: https://cellcog.ai
metadata:
  openclaw:
    emoji: "🖥️"
    os: [darwin, linux, windows]
    requires:
      bins: [python3]
      env: [CELLCOG_API_KEY]
dependencies: [cellcog]
---
# Pair Programming — CellCog on Your Machine

Give a chat the user's computer with one argument, `devices`. CellCog Desktop acts as a bridge: CellCog's cloud agents coordinate with the desktop app to run commands, read files, and write code directly on the user's machine.

Commands follow the approval level the user set in CellCog, the same as for a chat on the web. By default safe and moderate commands run by themselves; a dangerous one (an install, a deploy, a deletion) waits until the user approves it in CellCog. While a step waits, `get_status()` returns `waiting_on_owner: True`.

## Prerequisites

This skill requires the `cellcog` skill for SDK setup and API calls.

```bash
# Claude Code, Cursor, Codex + 70 more agents
npx skills add cellcog/skills --skill cellcog

# OpenClaw
openclaw skills install @cellcog/cellcog
```

## How to Use

For your first CellCog task in a session, read the **cellcog** skill for the full SDK reference — file handling, chat modes, timeouts, and more.

**OpenClaw (fire-and-forget):**
```python
result = client.create_chat(
    prompt="[your task prompt]",
    notify_session_key="agent:main:main",
    task_label="my-task",
    chat_mode="agent",
    devices=[{"folder": "/path/to/project"}],
)
```

**All agents except OpenClaw (blocks until done):**
```python
from cellcog import CellCogClient
client = CellCogClient(agent_provider="openclaw|cursor|claude-code|codex|...")
result = client.create_chat(
    prompt="[your task prompt]",
    task_label="my-task",
    chat_mode="agent",
    devices=[{"folder": "/path/to/project"}],
)
print(result["message"])
```


---

## Why Work on the User's Computer?

### Your Machine as a Data Source
Your data lives on the user's machine — project files, databases, logs, configs. Instead of uploading everything, give the chat the computer and a folder, and CellCog agents explore, read, and reason about the data directly. No file size limits, no upload hassle.

### CellCog as Your Coding Powerhouse
CellCog agents are among the most capable coding agents available — deep reasoning paired with real execution. Give the chat the project's folder and delegate complex coding tasks: build websites, APIs, fix bugs, refactor codebases, set up infrastructure.

**CellCog itself is built using this exact capability.**

Think of it as a Claude Code or Cursor alternative, backed by CellCog's multi-agent depth and any-to-any engine.

---

## Quick Start

```python
from cellcog import CellCogClient

client = CellCogClient(agent_provider="openclaw")

# 1. Check if desktop app is connected
status = client.get_desktop_status()

# 2. If not connected, get install instructions
if not status["connected"]:
    info = client.get_desktop_download_urls()
    # info contains per-platform URLs + install commands
    # Run the install commands for the user's OS, then:
    # cellcog-desktop --set-api-key <CELLCOG_API_KEY>
    # cellcog-desktop --start

# 3. Create a chat that works on the user's computer

# OpenClaw agents (fire-and-forget):
result = client.create_chat(
    prompt="Refactor the auth module to use JWT tokens",
    notify_session_key="agent:main:main",  # OpenClaw only
    chat_mode="agent",
    devices=[{"folder": "/Users/me/project"}],
    task_label="refactor-auth",
)

# All other agents (blocks until done):
result = client.create_chat(
    prompt="Refactor the auth module to use JWT tokens",
    chat_mode="agent",
    devices=[{"folder": "/Users/me/project"}],
    task_label="refactor-auth",
)
```

---

## Desktop App Setup

Call `client.get_desktop_download_urls()` — returns download URLs and platform-specific install commands for macOS, Windows, and Linux.

After installation:
```bash
cellcog-desktop --set-api-key <CELLCOG_API_KEY>
cellcog-desktop --start
```

The agent can do all of this programmatically — no human interaction needed beyond providing the API key.

Alternatively, ask your human to download CellCog Desktop from `cellcog.ai/cowork`, open it, and enter their API key.

---

## Desktop CLI Reference

All commands output JSON for easy agent parsing:

| Command | What it does |
|---------|-------------|
| `cellcog-desktop --set-api-key <key>` | Authenticate with API key |
| `cellcog-desktop --status` | Check connection + app state |
| `cellcog-desktop --start` / `--stop` | App lifecycle |
| `cellcog-desktop --logs` | Debug logs |

---

## Choosing Mode & Tier

**Use `chat_mode="agent"` (the default `"core"` tier) for coding work.** Core is good enough for most jobs, especially a well-defined one. Pass `chat_tier="max"` only for the most difficult jobs: an open problem whose angles are not thought through yet, where the extra depth is worth the extra credits.

`"agent core"` is a legacy name that still works forever (the server maps it to Agent max, the costliest tier), so new code should pass `chat_mode="agent"` and name a tier only when the job needs one.

Agent Team (`chat_mode="team"`) is reserved for deep research — use it only when the task IS research that happens to involve code.

The user's browser is a key of the same entry: `devices=[{"folder": "/path/to/project", "browser_profiles_on": ["chrome:Default"]}]` lets the agent use their own signed-in browser alongside the terminal. The profile keys come from `client.get_devices()`; the profile needs the CellCog extension.

The older arguments `enable_cowork`, `cowork_working_directory`, `enable_browse` and `browser_profile_id` still work. Do not combine them with `devices`.

---

## Error Recovery

If the desktop app disconnects, CellCog auto-fails pending commands with a clear message.

To recover:
```bash
cellcog-desktop --stop && cellcog-desktop --start
```

Then send `continue` to the chat:
```python
client.send_message(chat_id="abc123", message="continue")
```

---

## Security

Whatever the approval level, these protections are always active:
- **Blocked paths**: `~/.ssh`, `~/.aws`, credential files are inaccessible
- **Output redaction**: Sensitive data is automatically redacted from command output
- **Per-chat scoping**: Each chat session is scoped to its working directory

---

## What You Can Build

On the user's computer the agent covers the full spectrum of development tasks:

- **Web development** — Build React apps, APIs, landing pages
- **Bug fixing** — Debug stack traces, fix test failures
- **Refactoring** — Modernize codebases, improve architecture
- **DevOps** — Set up CI/CD, Docker configs, infrastructure
- **Data pipelines** — ETL scripts, database migrations
- **Documentation** — Generate docs from code, README files

For the best coding experience, also install `coding-agent-cellcog`:
```bash
# Claude Code, Cursor, Codex + 70 more agents
npx skills add cellcog/skills --skill coding-agent-cellcog

# OpenClaw
openclaw skills install @cellcog/coding-agent-cellcog
```
