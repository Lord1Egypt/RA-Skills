# Plutio

An [OpenClaw](https://openclaw.ai) skill for [Plutio](https://plutio.com/): list projects, people and tasks, and create or update tasks through the Plutio REST API.

Published on ClawHub as [`@grewingm/plutio`](https://clawhub.ai/grewingm/skills/plutio):

```bash
openclaw skills install @grewingm/plutio
```

## What it does

| Command | Purpose |
|---|---|
| `list-projects` | All projects in the workspace |
| `list-tasks` | Tasks in the workspace or on a task board |
| `create-task` | New task (needs `--board-id` and `--group-id` to show up in the Plutio UI) |
| `update-task` | Change or close a task, within what the Plutio API allows |
| `list-people` | Team members |

The CLI is a single Python 3 script, `scripts/plutio-cli.py`, standard library only (HTTP through `urllib.request`; nothing to `pip install`). It exchanges the Plutio app key and secret for a short-lived access token and caches the token locally.

## Setup

1. In Plutio, create an API application (Settings > API) and note the client ID and secret.
2. Enter them in the skill's settings in OpenClaw (`PLUTIO_SUBDOMAIN`, `PLUTIO_APP_KEY`, `PLUTIO_SECRET`; the last two are declared as secrets). In a terminal, the CLI reads them from those environment variables, from stdin with `--credentials-stdin`, or asks with a hidden prompt. They are never accepted as command-line flags (removed in 2.0.0), and the agent never asks for them in chat.
3. See [SKILL.md](SKILL.md) for usage and [references/setup-guide.md](references/setup-guide.md) for the full guide, including Windows/PowerShell.

## Security

ClawHub's security audit rated v1.0.1 **Review**, mainly for how credentials are passed and stored and for destructive operations without confirmation. The findings are tracked as [issues](../../issues) in this repo.

## Layout

```
SKILL.md                  agent instructions
scripts/plutio-cli.py     CLI
references/               API reference, setup guide, examples, PowerShell workflows
skill-card.md, _meta.json ClawHub metadata
```

## License

[MIT](LICENSE)
