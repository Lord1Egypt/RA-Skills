# Status 200 Uploads agent skill

An installable AI agent skill that lets OpenClaw, Claude Code, Cursor, and other MCP clients publish, schedule, and check social media posts through Status 200 Uploads.

Status 200 Uploads publishes to 9 platforms: TikTok, Instagram, Facebook, YouTube, X, LinkedIn, Pinterest, Threads, and Skool. It supports video uploads up to 5 GB, posting from Discord and Telegram bots, a REST API, and a hosted MCP server.

- Endpoint: `https://mcp.status200uploads.com/mcp` (Streamable HTTP)
- Sign-in: OAuth 2.0 gives access to all 17 tools. An API key gives access to 5 tools.
- Plan: the hosted MCP server is included on paid plans, from $9/mo. Posting to X also needs the X add-on ($9/mo on any plan).

## What is in this kit

```
status-200-uploads/
├── SKILL.md                          # The skill: tools, workflows, safety guardrails
├── README.md                         # This guide
└── examples/
    ├── 01-cross-post-clip-9-platforms.md
    ├── 02-schedule-week-from-folder.md
    └── 03-check-status-and-performance.md
```

The skill and the MCP connection are two separate pieces. The MCP server gives the agent the tools. The skill teaches the agent how to use them safely: check connections, prepare media, validate, confirm with you, then publish or schedule.

## Before you start

1. Have a Status 200 Uploads account on a paid plan (from $9/mo).
2. Connect at least one social network in the dashboard under Connections.
3. When the sign-in page asks, keep "Post and schedule for you" on if the agent may publish and schedule.

## Claude Code

1. Add the MCP server (with `--scope user` it is available in every project):

```bash
claude mcp add --transport http --scope user status200 https://mcp.status200uploads.com/mcp
```

2. Start Claude Code, type `/mcp`, pick `status200`, and sign in. Your browser opens the Status 200 Uploads page. Sign in, keep "Post and schedule for you" on, and click Allow.

3. Install the skill.

Personal (all projects):

```bash
git clone https://github.com/iBoyDroid/status-200-uploads-skill ~/.claude/skills/status-200-uploads
```

Or for one project only, from the project folder:

```bash
git clone https://github.com/iBoyDroid/status-200-uploads-skill .claude/skills/status-200-uploads
```

4. Ask Claude Code to use it, or type `/status-200-uploads`.

Claude Code can upload a video or image that is on your computer.

## Cursor

1. Add the MCP server to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

```json
{
  "mcpServers": {
    "status200": {
      "url": "https://mcp.status200uploads.com/mcp"
    }
  }
}
```

2. Open Cursor Settings, go to MCP, and sign in to `status200`. If the sign-in page says the app is not recognised, tick "I trust this app and accept the risk" and switch on "Post and schedule for you", then click Allow.

3. Install the skill.

User level (all projects):

```bash
git clone https://github.com/iBoyDroid/status-200-uploads-skill ~/.cursor/skills/status-200-uploads
```

Or project level, from the project folder:

```bash
git clone https://github.com/iBoyDroid/status-200-uploads-skill .cursor/skills/status-200-uploads
```

Cursor also reads skills from `.agents/skills/` and `~/.agents/skills/`.

## OpenClaw

1. Add the MCP server and sign in:

```bash
openclaw mcp add status200 --url https://mcp.status200uploads.com/mcp --transport streamable-http --auth oauth
openclaw mcp login status200
openclaw mcp doctor status200 --probe
```

Or write it into the OpenClaw config:

```json
{
  "mcp": {
    "servers": {
      "status200": {
        "url": "https://mcp.status200uploads.com/mcp",
        "transport": "streamable-http",
        "auth": "oauth",
        "enabled": true
      }
    }
  }
}
```

2. Install the skill from Git:

```bash
openclaw skills install git:iBoyDroid/status-200-uploads-skill
```

Add `--global` to install it to `~/.openclaw/skills` for all local agents. Or copy the kit by hand into the workspace `skills/` folder so that `SKILL.md` is at `<workspace>/skills/status-200-uploads/SKILL.md`.

## Claude Desktop and generic MCP clients

**Claude on the web and Claude Desktop:** open Customize, then Connectors, click + Add, choose Add custom connector, and paste (on Claude Team and Enterprise an Owner adds it under Organization settings):

```
https://mcp.status200uploads.com/mcp
```

Then sign in on the Status 200 Uploads page. Claude cannot hand over a file from the chat, so use a file from your media library or a Google Drive, Dropbox, or OneDrive share link.

**Any MCP client that supports remote Streamable HTTP servers with OAuth:** add the same address and sign in.

```json
{
  "mcpServers": {
    "status200": {
      "url": "https://mcp.status200uploads.com/mcp"
    }
  }
}
```

**Clients that cannot sign in** can send an API key instead (paid plans). Make the key in the dashboard under API (it starts with `rl_`). This gives 5 tools only: `status200_server_info`, `status200_create_post`, `status200_create_post_site_v2`, `status200_upload_media_from_url`, `status200_get_media_status`.

```json
{
  "mcpServers": {
    "status200": {
      "url": "https://mcp.status200uploads.com/mcp",
      "headers": {
        "Authorization": "Bearer rl_your_api_key"
      }
    }
  }
}
```

Never commit an API key to a repository. Prefer the OAuth sign-in whenever the client supports it.

If your client can load skills, place this kit's folder where that client reads skills, with `SKILL.md` at the top of the folder.

## Quickstart

Try one of these after setup:

- "List my Status 200 Uploads profiles and the networks connected to each one."
- "Post the video ./clip.mp4 to TikTok, Instagram, and Skool. Show me the plan first."
- "Which of my posts from the last 30 days got the most views?"

More prompts are in [`examples/`](examples/).

By default the skill makes the agent show you the post and ask for confirmation before anything goes live.

## The 17 tools (OAuth sign-in)

| Group | Tools |
| --- | --- |
| Accounts and plan | `status200_list_accounts`, `status200_get_usage`, `status200_get_posting_options` |
| Media | `status200_list_media`, `status200_upload_media_from_url`, `status200_create_upload_link`, `status200_finish_upload`, `status200_get_media_status` |
| Publishing | `status200_validate_post`, `status200_publish_post`, `status200_retry_post` |
| Scheduling | `status200_schedule_post`, `status200_update_scheduled_post`, `status200_cancel_scheduled_post` |
| History and performance | `status200_get_post`, `status200_list_posts`, `status200_get_post_performance` |

## Troubleshooting

- **The agent cannot see the tools:** check `https://mcp.status200uploads.com/health`, then sign in again.
- **The agent can read but not post:** "Post and schedule for you" was off during sign-in. Disconnect the app in the dashboard under API, connect it again, and turn that switch on.
- **`plan_limit_reached`:** the account is on the Free plan. The hosted MCP server needs a paid plan.
- **A network has to be reconnected:** the agent gets a `connect_url`. Open it, reconnect the network, and try again.
- **Only 5 tools appear:** the client connected with an API key. Use the OAuth sign-in for all 17 tools.

## Links

- Website: https://status200uploads.com
- MCP setup guide: https://status200uploads.com/integrations/mcp
- Official MCP Registry: `com.status200uploads/status-200-uploads` (https://registry.modelcontextprotocol.io)
- Glama: https://glama.ai/mcp/connectors/com.status200uploads/status-200-uploads
