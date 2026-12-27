# Setup

How to get from nothing to a working `oni` connection, and how to keep this Skill current. SKILL.md has the short Connect steps; this file has the detail.

## Install OniScholar Desktop

OniScholar Desktop is free and runs on macOS 13+ and 64-bit Windows 10/11. It bundles `oni` and its runtime; no Node.js install is needed.

When `oni` cannot be found, tell the user this Skill needs OniScholar Desktop and ask whether you should download and install it. If they decline, give them https://onischolar.com/desktop and continue once they have installed it. If you run in the cloud or on a remote machine, you cannot install it for them: give the link only.

With the user's agreement, run the snippet for their system. Download only from `dl.onischolar.com`.

macOS (picks the Apple silicon or Intel build):

```bash
arch=$(uname -m | sed 's/x86_64/x64/')
ver=$(curl -fsSL https://dl.onischolar.com/desktop/latest-mac.yml | awk '/^version:/{print $2}')
dmg="${TMPDIR:-/tmp}/OniScholar-$ver.dmg"
curl -fL -o "$dmg" "https://dl.onischolar.com/desktop/OniScholar-$ver-$arch.dmg"
mnt=$(hdiutil attach -nobrowse "$dmg" | awk -F'\t' '/\/Volumes\//{print $NF}')
ditto "$mnt/OniScholar.app" /Applications/OniScholar.app
hdiutil detach "$mnt" && rm "$dmg"
open -a OniScholar
```

Windows PowerShell (the installer asks the user to click through a few steps):

```powershell
$ver = ((Invoke-RestMethod https://dl.onischolar.com/desktop/latest.yml) -split "`n" | Where-Object { $_ -match '^version:' }) -replace 'version:\s*', ''
$exe = "$env:TEMP\OniScholar-$ver-x64.exe"
Invoke-WebRequest "https://dl.onischolar.com/desktop/OniScholar-$ver-x64.exe" -OutFile $exe
Start-Process $exe -Wait
```

Then ask the user to open OniScholar once, and run the Connect steps in SKILL.md again. Desktop updates itself afterwards, and each version ships the matching Skill.

## Locate `oni`

| Where | Launcher |
| --- | --- |
| PATH | `oni` |
| macOS app | `/Applications/OniScholar.app/Contents/Resources/cli/oni` |
| Windows, default folder | `& "$env:LOCALAPPDATA\Programs\OniScholar\resources\cli\oni.cmd"` |
| Windows, custom folder | `<install folder>\resources\cli\oni.cmd` |

Every reference file writes plain `oni`; substitute the launcher you found. `oni version --json` confirms it runs without contacting Desktop.

## Connection

Desktop starts a local service when it opens (default `http://127.0.0.1:23120`) and writes the connection details to `agent.json` in its data folder, readable only by the user and removed when Desktop quits:

| OS | `agent.json` |
| --- | --- |
| macOS | `~/Library/Application Support/OniScholar/agent.json` |
| Windows | `%APPDATA%\OniScholar\agent.json` |
| Linux | `~/.config/OniScholar/agent.json` (or `$XDG_CONFIG_HOME/OniScholar/agent.json`) |

`oni` resolves the connection in this order and uses the first that applies:

1. `--url` and `--token` together
2. `ONI_URL` and `ONI_TOKEN` together
3. `--config <path>` or `ONI_CONFIG`
4. The `agent.json` above
5. `http://127.0.0.1:23120` with no token (every library command then fails with `ONI_TOKEN_MISSING`)

Half a pair (`--url` without `--token`, or one of the two variables) is an error. Only loopback addresses (`localhost`, `127.0.0.1`, `::1`) are accepted. In normal use, pass none of these: option 4 applies.

`oni status --json` reports `data.connected` (service reachable, API version matches), `data.authenticated` (token accepted; when `false`, `data.authError` says why), `data.baseUrl` and `data.connectionSource` (`argument`, `environment`, `config` or `default`).

## Remote and cloud agents

The local service accepts loopback connections only. An agent on another machine can still work on a library folder that is mounted or synced to it, but every `oni` command that talks to Desktop must run on the computer where Desktop is installed.

## Install and refresh this Skill

`oni setup` copies the Skill bundled with Desktop into an agent's Skill folder. It does not contact Desktop and writes no credentials.

| Command | Installs to |
| --- | --- |
| `oni setup claude --json` | `~/.claude/skills/onischolar` |
| `oni setup codex --json` | `~/.agents/skills/onischolar` |
| `oni setup claude --scope project --json` | `.claude/skills/onischolar` in the current directory |
| `oni setup codex --scope project --json` | `.agents/skills/onischolar` in the current directory |
| `oni setup codex --target <dir> --json` | `<dir>` (any other agent: point it at that platform's Skill folder plus `/onischolar`) |

`--source <dir>` installs from another Skill folder instead of the bundled one. The result is `data.agent`, `data.scope`, `data.source`, `data.target` and `data.updated`; `updated: true` means at least one file changed, so re-read SKILL.md; a copy that already matches stays as it is (`updated: false`). Run it when starting a task that builds or writes; read-only and planning tasks use the installed copy as it is.

After the first install, the user calls the Skill as `/onischolar` in Claude Code and `$onischolar` in Codex. The agent may need a restart to see it.
