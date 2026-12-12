---
name: plugkit
description: Let AI agents publish, reply to messages and comments, and read analytics on your social accounts (Instagram, Facebook, TikTok, YouTube, X, LinkedIn, Bluesky, WhatsApp, Telegram) through the hosted PlugKit MCP server.
homepage: https://plugkit.co/?utm_source=clawhub&utm_medium=directory&utm_campaign=listing
---

# PlugKit

PlugKit is a hosted MCP server at `https://api.plugkit.co/mcp` (Streamable
HTTP). Once it is connected, the agent can publish and schedule posts, read and
answer DMs and comments, run comment-to-DM automations, and pull analytics on
the social accounts linked in the user's PlugKit workspace. It needs a PlugKit
account (paid plans, 7-day free trial) with at least one connected account.

This skill holds no code and no credentials: it tells the agent how to connect
the server and how to use its tools safely.

## 1. Connect the server (the user does this once)

Connecting is the user's job, not the agent's: an agent must never ask for an
API key in chat. Pick the line for the runtime.

OpenClaw (OAuth):

```bash
openclaw mcp set plugkit '{"url":"https://api.plugkit.co/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login plugkit
```

Hermes Agent (API key from plugkit.co/dashboard, stored in `~/.hermes/.env`):

```bash
hermes mcp add plugkit --url https://api.plugkit.co/mcp --auth header
hermes mcp test plugkit
```

Any other MCP client: add a remote server named `plugkit` with the URL above.
OAuth clients get a PlugKit consent screen where the user picks read-only
(`mcp:read`) or full access (`mcp:write`). Other clients send
`Authorization: Bearer <key>`.

Per-client steps: https://docs.plugkit.co/mcp/clients

## 2. Use it

1. **Start with `whoami`.** It returns the profiles (brands), their connected
   accounts, and what each platform supports. Almost every other tool needs a
   `profileId` or an `accountId` from it.
2. **Read before you write.** `list_posts`, `list_conversations`,
   `get_engagement_summary` and `list_engagement` are read-only.
3. **Publishing and replying are public.** `create_post`, `publish_post`,
   `send_message`, `reply_to_engagement` and `reply_to_comment` act under the
   user's name. Show the exact text, media and target accounts, and wait for an
   explicit yes.
4. **Media must be hosted by PlugKit.** Check `list_media` first; use
   `upload_media` for a direct file URL. A share link that opens a web page
   makes publishing fail.
5. **Ads never spend without consent.** Campaigns, ad sets and ads are created
   paused, budgets are in minor units (2000 = 20.00). Only set
   `status: "ACTIVE"` after the user approves the amount and the audience.

Platform limits worth knowing: WhatsApp and Telegram send messages, not posts;
a LinkedIn account is the member's profile (no messaging, no analytics); a
Bluesky post is 300 characters at most.

Built-in workflows (MCP prompts): `publish`, `inbox`, `report`.

Full tool reference: https://docs.plugkit.co/mcp/tools
