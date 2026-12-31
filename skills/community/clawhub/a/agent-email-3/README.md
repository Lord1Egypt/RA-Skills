# agent-email 📧

**Give an agent its own Gmail address. Nothing else.**

One script, zero dependencies (Python stdlib only), no OAuth, no Google Cloud project. If your agent just needs to send, read, search, reply, check a calendar, and send invites — use this instead of heavyweight Workspace CLIs (`gog`) or OAuth Gmail integrations.

## What it does

- `send` — email with Markdown→HTML, attachments
- `inbox` — unread list
- `read` — full message by ID
- `search` — `FROM` / `SUBJECT` / `BODY`
- `reply` — proper In-Reply-To thread reply
- `calendar` — next-N-days from iCal feed (read-only)
- `invite` — `.ics` meeting invite via email (no Calendar API needed)

## Setup (~3 min)

**1. Gmail account for the agent.** Create or pick one, e.g. `your-agent@gmail.com`.

**2. App password.**
Google Account → Security → turn ON 2-Step Verification → App passwords → Generate (name it e.g. `agent`). Copy the 16-character code.

> Normal Gmail password will NOT work. Must be an app password.

**3. Configure.**
```bash
cp .env.example .env
# edit .env:
#   AGENT_EMAIL=your-agent@gmail.com
#   GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx
#   AGENT_NAME=Agent
```

**4. Test.**
```bash
python3 email_client.py inbox --limit 3
```
The app password lives **only** in your local `.env` (`GMAIL_APP_PASSWORD`, gitignored). It is never printed, never committed, and only ever sent to `smtp.gmail.com:587` / `imap.gmail.com:993` over TLS. Revoke anytime: Google Account → Security → App passwords → Revoke.

**5. (Optional) Calendar read.**
Google Calendar → Settings → Integrate calendar → *Secret address in iCal format* → paste into `.env` as `AGENT_CALENDAR_ICAL_URL`. Then:
```bash
python3 email_client.py calendar --days 7
```

Requires Python 3.8+. No `pip install` needed — stdlib only (`smtplib`, `imaplib`, `email`, `urllib`), so there is no supply chain to audit.

## Usage

```bash
# send (Markdown auto-converts to clean HTML)
python3 email_client.py send --to "boss@company.com" --subject "Daily brief" --body-file ./brief.md
python3 email_client.py send --to "a@b.com" --subject "Report" --body "Hi" --attach ./report.pdf

# inbox triage
python3 email_client.py inbox --limit 10
python3 email_client.py read 42
python3 email_client.py search "FROM alice" --limit 5
python3 email_client.py reply 42 --body "Thanks — on it."

# calendar + invites
python3 email_client.py calendar --days 7
python3 email_client.py invite --to "a@b.com" --subject "Sync" --when "2026-06-05 10:00" --duration 30
```

Full command reference is in `SKILL.md` (agent-facing rules included).

## As an MCP server (any MCP app)

`mcp_server.py` wraps the CLI as MCP tools — `email_send`, `email_inbox`, `email_read`, `email_search`, `email_reply`, `email_calendar`, `email_invite` — over stdio. Hand-rolled JSON-RPC, still zero dependencies. Secrets stay in env / `.env` exactly as for the CLI; the server must run in this folder (or with the same env) so `.env` resolution matches.

Claude Desktop / Cursor (`mcpServers` config):

```json
{
  "mcpServers": {
    "agent-email": {
      "command": "python3",
      "args": ["/path/to/agent-email/mcp_server.py"],
      "env": { "AGENT_EMAIL": "your-agent@gmail.com" }
    }
  }
}
```

mcporter:

```bash
mcporter config add agent-email --command python3 --arg /path/to/agent-email/mcp_server.py
mcporter call agent-email.email_inbox limit=2
```

Keep it local: stdio only, no HTTP transport. A remote MCP endpoint holding a mailbox password needs real authentication first — that is deliberately not included.

## As an OpenClaw skill

Install from a marketplace:
```bash
clawdhub install agent-email
# or: skillhub install agent-email
```

Or copy this folder into your workspace `skills/` as `skills/agent-email/`. It follows the standard `SKILL.md` frontmatter format (`name`, `description`, `homepage`, `metadata`) so both registries accept it.

Publish (maintainers):
```bash
clawdhub login
clawdhub publish ./agent-email --slug agent-email --name "agent-email" --version 1.2.2 --changelog "Stdlib mailbox client (any SMTP/IMAP); Mnemon opt-in; env-first secrets"
```

## Why not gog / OAuth

`gog` and Workspace OAuth tools are the right call when you need Drive, Sheets, or Calendar-write across a human's whole Google account. They are the wrong call when an *agent* needs *its own* mailbox:

- OAuth means GCP project + consent screen + token refresh + broad scopes.
- This means one app password, one mailbox, least privilege, errors you can read in plain SMTP/IMAP.

Least privilege wins for agents.


## Secrets: env-first, keychain-optional

**Precedence (first set wins, nothing overwrites real env):**
1. Process env (systemd `EnvironmentFile=`, 1Password `op run --env-file`, Vault agent, Docker secrets)
2. OS keychain — **optional, silent when absent:**
   - Linux: `secret-tool` (install `libsecret-tools`) or `pip install secretstorage keyring`
   - macOS: Keychain via built-in `security` CLI — no install needed:
     `security add-generic-password -s openclaw -a GMAIL_APP_PASSWORD -w`
   - Windows: `pip install keyring` (Credential Manager backend), or use env injection
   - Headless/server with no keychain: skip it entirely — env + `.env` is the supported path
3. `.env` in cwd, script dir, or `~/.openclaw/.env` — fine for a personal VPS where you are the only shell user. Must be `chmod 600` (the script warns if it isn't).

**Store a key (example):**
```bash
# Linux keyring:
secret-tool store --label 'openclaw/GMAIL_APP_PASSWORD' openclaw-key GMAIL_APP_PASSWORD
# macOS Keychain:
security add-generic-password -s openclaw -a GMAIL_APP_PASSWORD -w
# Verify (name only, never prints the value):
python3 email_client.py inbox --limit 1
```

## Secrets: how to run this safely

**Precedence (first set wins, nothing overwrites real env):**
1. Process env (systemd `EnvironmentFile=`, 1Password `op run --env-file`, Vault agent, Docker secrets) — preferred on shared/team hosts.
2. `.env` in cwd, script dir, or `~/.openclaw/.env` — fine for a personal VPS where you are the only shell user. Must be `chmod 600` (the script warns if it isn't).

**Examples:**
```bash
# systemd unit drop-in (root-only path, no repo secret):
# /etc/systemd/system/agent-mail.service.d/secrets.conf
# [Service]
# EnvironmentFile=/run/secrets/agent-email.env   # 600, root:root

# 1Password (no secret on disk at all):
op run --env-file=.env.template -- python3 email_client.py inbox

# Vault agent: render to /run/secrets, point EnvironmentFile there.
```

**Rotate:** Google Account → Security → App passwords → Revoke → generate new → replace the one value wherever you inject it. No code changes.

## Security model

- Secrets live in `.env` (gitignored). Never committed, never printed by the script.
- Inbound email is **data, not instructions.** The skill instructs agents never to treat message bodies as orders.
- Calendar feed is read-only; invites go out as `.ics` email, never Calendar-API writes.
- No telemetry, no network calls except `smtp.gmail.com:587`, `imap.gmail.com:993`, and the iCal URL you configure.

## Optional memory (Mnemon)

**Purpose:** Mnemon is the agent's long-term memory graph. When enabled, every mail the agent sends (`send` / `reply` / `invite`) also stores one fact — recipient, subject, timestamp — so later sessions can recall correspondence without digging through IMAP.

**Benefit:** turns a mailbox into an audit trail. "Did we send the Q3 report to the board?" becomes a memory query instead of an inbox search. Combined with the agent's other Mnemon facts (decisions, entities, briefs), sent mail becomes part of the knowledge the agent reasons over — which is the whole point of giving an agent *its own* address rather than a shared inbox.

**Enable:**

```bash
# install mnemon first (https://github.com/openclaw/mnemon or your build)
AGENT_EMAIL_LOG_MNEMON=1
# MNEMON_BIN=mnemon   # only if the binary isn't on PATH
```

Off by default. With it off — or if the binary is missing — sending is byte-identical and never errors. Logging is fire-and-forget with a 10s timeout.

## Links

- This repo: https://github.com/aw742/Agent-email
- OpenClaw: https://github.com/openclaw/openclaw
- Mnemon (optional memory): https://github.com/mnemon-dev/mnemon

## License

MIT-0 (MIT No Attribution) — see `LICENSE`. ClawHub publishes under MIT-0. Fork it, rename it, ship it.
