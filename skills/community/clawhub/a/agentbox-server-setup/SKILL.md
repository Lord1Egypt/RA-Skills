---
name: agentbox-server-setup
description: Self-contained deployment and low-RAM tuning skill for installing AgentBox on a Linux server, VPS, Raspberry Pi, or 2 GB ARM64 box. Bundles all readable Bash/Python scripts, config templates, and systemd units inside the package so your agent can set up multi-CLI AI agents (Claude Code, Codex, Gemini/Antigravity, DeepSeek, OpenCode) side by side with RAM guards (`heavy`), event-driven watchers (`waitfor`), shared memory sync (`agent-sync`), and the local `boxlive` web console—without cloning or downloading external code.
license: AGPL-3.0
compatibility: Requires a Linux server, VPS, Raspberry Pi, or ARM64/x86_64 SBC (1-4 GB RAM) with SSH access, util-linux (flock), and Python 3.11+ (recommended for TOML config parsing). Bring Your Own Subscription (BYOS) for CLI agents.
metadata:
  author: Mike-xi
  version: "0.2.0"
  repository: "https://github.com/Mike-xi/agentbox"
---

# AgentBox Server Setup & Low-RAM Tuning (Self-Contained)

Turn a fresh Linux server, low-end VPS, Raspberry Pi, or 2 GB ARM64 box into a reliable 24/7 multi-CLI AI agent host using the **bundled, zero-dependency AgentBox toolkit** (~15 MB RAM footprint, GNU AGPL-3.0).

Everything needed to install and configure AgentBox is **included directly inside this skill package as readable plain-text files** — no external repository cloning, no remote downloads, and no third-party dependencies are required.

## Bundled Package Layout

Let `SKILL_DIR` denote the local directory containing this `SKILL.md`:

- `scripts/install.sh` — Transparent user-space installer (copies bundled commands to `~/.local/bin` and starter configs to `~/.agentbox`, zero `sudo`).
- `scripts/bin/` — 8 readable, zero-dependency CLI scripts (`agentbox`, `agent-runner`, `agent-sync`, `boxcheck`, `boxlive`, `btw`, `heavy`, `waitfor`).
- `scripts/privacy-audit.py` — Static local scanner to check a workspace for accidental secret or PII leaks before sharing.
- `assets/config.example.toml` — Starter AgentBox configuration template.
- `assets/systemd/` — Optional user-level `systemd` units (`agentbox-web.service`, `agent-sync.service`, `agent-sync.timer`).
- `assets/workspace/` — Starter `AGENTS.md` and `memory/MEMORY.md` templates.
- `references/config-recipes.md` — RAM-tier `memory_guard` presets, notification hook examples, and everyday command reference.
- `references/low-ram-checklist.md` — Practical 1–2 GB Linux survival checklist (`zram`, lightweight tools, `oom_score_adj`).
- `LICENSE` — GNU AGPL-3.0 full license text.

## Scope & Prerequisites

Before running any setup command, make sure the user understands what this skill requires:

- **Target machine**: A Linux host (Debian, Ubuntu, Raspberry Pi OS, or Armbian on ARM64 or x86_64) accessible locally or over SSH. This skill is **not** for setting up a macOS/Windows desktop IDE; it deploys a lightweight headless Linux server harness.
- **Bring Your Own Subscriptions (BYOS)**: AgentBox orchestrates official CLI agents the user already pays for (`claude`, `codex`, `gemini` / `agy`, `dsh`, `opencode`, `droid`). It does not include LLM API keys or require a third-party cloud account.
- **Zero-root core install**: AgentBox installs entirely in user space (`~/.local/bin` and `~/.agentbox`). Only optional OS tuning (such as enabling `zram`/swap or `loginctl enable-linger`) needs elevated privileges — **always ask the user for explicit confirmation before running any `sudo` command**.

## Safety Rules

1. Install exclusively from the readable files bundled in this skill package. Never download or pipe remote scripts into a shell interpreter.
2. Show `scripts/install.sh` (and any bundled script the user asks to inspect) before executing it.
3. Never bind `boxlive` to `0.0.0.0` on an untrusted public network. Default to `127.0.0.1` (accessed via SSH port forwarding) or a private mesh IP (such as Tailscale).
4. Never commit API keys, webhook URLs, chat IDs, or private paths into Git. Store secrets in `chmod 600` environment files outside any repository.
5. Ask for explicit user confirmation before modifying existing `systemd` units, shell rc files, or system swap configuration.

---

## Step 1: Target Host Audit (Preflight Check)

Run these read-only checks on the target Linux host (locally if already on the box, or over SSH) to collect baseline telemetry:

```bash
uname -a
free -h
swapon --show
df -h ~
python3 --version
command -v flock systemctl || true
```

Check which CLI agents are already installed:

```bash
for cmd in claude codex gemini agy dsh opencode droid; do
  printf "%-10s %s\n" "$cmd" "$(command -v "$cmd" || echo 'not found')"
done
```

Evaluate the findings before proceeding:
- **Python version**: Python 3.11+ is strongly recommended so standard-library `tomllib` parses `~/.agentbox/config.toml` directly.
- **`flock` missing**: Note that `util-linux` is needed for `heavy` lock serialization.
- **RAM <= 2 GB and zero swap/zram**: Recommend configuring `zram` or a modest swap file (see [references/low-ram-checklist.md](references/low-ram-checklist.md)) before running multiple agents concurrently, and ask permission before making any OS-level change.
- **No CLI agents installed yet**: Proceed with installing AgentBox first, then help the user install and authenticate at least one CLI agent they use.

---

## Step 2: Self-Contained User-Space Installation

Locate `SKILL_DIR` (the local directory where this `SKILL.md` resides) and display the bundled installer so the user can review every line before running it:

```bash
cat "$SKILL_DIR/scripts/install.sh"
```

After user confirmation, run the bundled installer (pure user-space copy into `~/.local/bin` and `~/.agentbox`, zero `sudo`, zero network access):

```bash
bash "$SKILL_DIR/scripts/install.sh"
```

> **Setting up a remote Linux server from your laptop?** Copy the reviewed local `$SKILL_DIR` folder directly to the target host over SSH (e.g., `scp -r "$SKILL_DIR" <user>@<server-ip>:/tmp/agentbox-server-setup`) and run `bash /tmp/agentbox-server-setup/scripts/install.sh` on the remote host. No external download is needed on the server either.

Ensure `~/.local/bin` is on `PATH` (check with `echo "$PATH"`; if missing, offer to append `export PATH="$HOME/.local/bin:$PATH"` to `~/.bashrc` or `~/.profile` with user confirmation), then run the built-in diagnostics:

```bash
agentbox doctor
agentbox status
```

---

## Step 3: Interactive Configuration (`~/.agentbox/config.toml`)

Ask the user three short questions to tailor `~/.agentbox/config.toml`:

1. **Which CLI agents** do you plan to run on this box (e.g., Claude Code + Codex, or Claude Code + Gemini)?
2. **Primary workspace path**: Use default `~/work` or an existing folder for shared `AGENTS.md`, `MEMORY.md`, and `skills/`?
3. **Notification channel (optional)**: SSH/Web UI only for now, or plug in a Telegram / Feishu / Slack / `cc-connect` webhook hook?

Edit `~/.agentbox/config.toml` using the presets in [references/config-recipes.md](references/config-recipes.md):
- Set `[core].primary_workspace`, `skills_dir`, `memory_dir`, and `wait_budget_sec` (default `150` seconds for IM-friendly sync/async handoff).
- Tune `[memory_guard]` thresholds to match host RAM (see `references/config-recipes.md` for 1–2 GB, 4 GB, and 8 GB+ presets).
- Keep only the `[agents.<name>]` sections the user actually uses, with `oom_score_adj` set higher (`800`–`900`) on secondary/standby agents so the Linux kernel protects the primary session under memory pressure.

Run the first atomic content-diff sync and verify workspaces are populated cleanly:

```bash
agentbox sync --verbose
```

---

## Step 4: Configure Low-RAM Guardrails in Shared `AGENTS.md`

So every CLI agent on the box follows the same survival discipline automatically:
- If the user's primary workspace (`~/work/AGENTS.md`) does not have an `AGENTS.md` yet, offer to seed it from the bundled template `$SKILL_DIR/assets/workspace/AGENTS.md`.
- Otherwise, review their existing `AGENTS.md` and help add these operational rules (full details in [references/low-ram-checklist.md](references/low-ram-checklist.md)):
  - **Serialize spikes with `heavy`**: Prefix RAM/CPU-intensive commands (`ffmpeg`, LaTeX, Chromium/Playwright, LibreOffice, large builds) with `heavy <cmd>` so only one runs at a time across all agent windows. Check lock state via `heavy --status`.
  - **Replace `sleep` polling with `waitfor`**: For CI runs, remote GPU renders, or long downloads, register an event-driven watcher (`waitfor <name> --until <pattern> -- <check-cmd>`) instead of holding an agent turn open.
  - **Escalate browser tools strictly**: Static pages -> `curl` -> lightweight JS fetch (`lightpanda` ~30 MB) -> full headless Chromium only when screenshots or login UI are truly required (always wrapped in `heavy` and closed immediately).
  - **Offload GPU/heavy compute**: Keep the low-RAM box as an always-on orchestrator and dispatch training, 3D renders, or heavy media encodes to external compute, monitored via `waitfor`.

Run `agentbox sync --verbose` again so all configured agent workspaces receive the updated rules without breaking prompt caches (content-diff sync preserves mtimes when unchanged).

---

## Step 5: Launch `boxlive` Web Console & User-Level `systemd` Services

Start with a quick foreground smoke test bound strictly to localhost:

```bash
agentbox web --host 127.0.0.1 --port 8765
```

Let the user verify access safely via SSH port forwarding from their laptop:

```bash
ssh -L 8765:127.0.0.1:8765 <user>@<server-ip>
# Then open http://127.0.0.1:8765 in a local browser
```

If the user wants `boxlive` and hourly `agent-sync` to survive reboots, **ask for confirmation first**, then copy the bundled unit files from `$SKILL_DIR/assets/systemd/`:

```bash
mkdir -p ~/.config/systemd/user
cp "$SKILL_DIR/assets/systemd/agentbox-web.service" ~/.config/systemd/user/
cp "$SKILL_DIR/assets/systemd/agent-sync.service" ~/.config/systemd/user/
cp "$SKILL_DIR/assets/systemd/agent-sync.timer" ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now agentbox-web.service agent-sync.timer
systemctl --user status agentbox-web.service --no-pager
```

Notes on remote phone/laptop access:
- If the user has **Tailscale** installed, edit `~/.config/systemd/user/agentbox-web.service` to bind `--host <tailscale-ip>` instead of `127.0.0.1`. Only add `--allow-send` if they explicitly want interactive prompt submission from the browser.
- To keep user-level systemd services running after SSH logout, inform the user they can optionally run `sudo loginctl enable-linger "$USER"` (only with explicit confirmation).

---

## Step 6: Final Verification & Privacy Audit

Run the end-to-end health check before wrapping up:

```bash
agentbox status
heavy --status
waitfor list
```

If the user plans to share or back up their workspace configuration to Git, run the bundled local static privacy scanner first:

```bash
python3 "$SKILL_DIR/scripts/privacy-audit.py" ~/work
```

Summarize for the user:
1. Installed commands in `~/.local/bin` and active CLI agents detected by `agentbox doctor`.
2. Memory guard preset and any swap/`zram` notes for their RAM tier.
3. Exact URL / SSH tunnel command to open `boxlive`.
4. Quick-reference cheat sheet (`agentbox status`, `agentbox sync`, `heavy <cmd>`, `waitfor`, `agentbox btw`).
5. Upstream open-source project link for release notes, updates, and issue tracking: `https://github.com/Mike-xi/agentbox` (GNU AGPL-3.0).

---

## License & Upstream Project

All scripts and templates required by this skill are bundled directly in this package under the **GNU AGPL-3.0** license (see bundled `LICENSE`). Upstream documentation, issue tracker, and future releases are published at `https://github.com/Mike-xi/agentbox`.
