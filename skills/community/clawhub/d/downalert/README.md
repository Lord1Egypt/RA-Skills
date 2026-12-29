# DownAlert Skill

DownAlert is a portable Agent Skill for checking live status, probe latency, and outages across major AI services, remote MCP servers, and AI infrastructure services. As of December 27, 2026, DownAlert tracks 71 services: 14 AI services, 24 remote MCP servers, and 33 AI infrastructure services, including Railway, Render, Fly.io, AWS Bedrock, Azure OpenAI, Vertex AI, Exa, Tavily, LangSmith, Inngest, fal.ai, LiveKit Cloud, Cohere, Convex, Qdrant Cloud, Turso, Resend, PostHog, Vercel, Supabase, and Neon. The catalog grows over time, and `https://downalert.ai/api/v1/status.json` plus the MCP server at `https://downalert.ai/api/mcp` are the live sources of truth.

The skill reads public, unauthenticated endpoints:

- JSON snapshot: `https://downalert.ai/api/v1/status.json`
- Incidents: `https://downalert.ai/api/v1/incidents.json`
- Per-service JSON: `https://downalert.ai/api/v1/service/<slug>.json`
- Atom feed: `https://downalert.ai/feed.xml`
- MCP server: `https://downalert.ai/api/mcp`
- Live dashboard: `https://downalert.ai`

Repository layout:

```
downalert-skill/
├── SKILL.md
├── README.md
└── LICENSE
```

License: MIT-0 (see `LICENSE`).

## Install

### Clone from GitHub

```bash
git clone https://github.com/downalert/downalert-skill.git
```

The repository root is the skill folder itself, so copy the cloned folder to the skills directory for your agent below.

### OpenClaw and ClawHub

Install from ClawHub once published:

```bash
clawhub install downalert
```

Or install directly from a local clone:

```bash
openclaw skills install ./downalert-skill
```

You can also copy the folder into an OpenClaw workspace:

```bash
mkdir -p /path/to/openclaw-workspace/skills
cp -R ./downalert-skill /path/to/openclaw-workspace/skills/downalert
```

Personal skills can also live in `~/.agents/skills/downalert/`.

### Claude Code

Project skill:

```bash
mkdir -p .claude/skills
cp -R ./downalert-skill .claude/skills/downalert
```

User skill:

```bash
mkdir -p ~/.claude/skills
cp -R ./downalert-skill ~/.claude/skills/downalert
```

Optional MCP connection so Claude can call the DownAlert tools directly:

```bash
claude mcp add --transport http downalert https://downalert.ai/api/mcp
```

### Codex

Project or repository:

```bash
mkdir -p .agents/skills
cp -R ./downalert-skill .agents/skills/downalert
```

User:

```bash
mkdir -p ~/.agents/skills
cp -R ./downalert-skill ~/.agents/skills/downalert
```

### Cursor

Project skill:

```bash
mkdir -p .cursor/skills
cp -R ./downalert-skill .cursor/skills/downalert
```

User skill:

```bash
mkdir -p ~/.cursor/skills
cp -R ./downalert-skill ~/.cursor/skills/downalert
```

`~/.agents/skills/downalert/` also works for Cursor.

Optional MCP connection (`.cursor/mcp.json` in a project or `~/.cursor/mcp.json` globally):

```json
{
  "mcpServers": {
    "downalert": {
      "url": "https://downalert.ai/api/mcp"
    }
  }
}
```

### Hermes

Copy the folder into the Hermes skills directory:

```bash
mkdir -p ~/.hermes/skills
cp -R ./downalert-skill ~/.hermes/skills/downalert
```

Or install `SKILL.md` directly from GitHub:

```bash
hermes skills install https://raw.githubusercontent.com/downalert/downalert-skill/main/SKILL.md --name downalert
```

### Grok Bot

Add the DownAlert Alerts template:

`https://x.ai/bot/h19366w12BUEaJayM3Awa`

Setup instructions for other agents are at `https://downalert.ai/bots`.
