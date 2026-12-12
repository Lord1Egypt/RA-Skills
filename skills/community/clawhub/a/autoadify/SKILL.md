---
name: autoadify
description: >-
  Plan, write, schedule and publish social media posts with Autoadify (Instagram,
  Facebook, TikTok, LinkedIn, X, YouTube, Threads, Bluesky) through its hosted MCP
  server: posts about products from the user's connected store, the Autoadify media
  library, and AI image and video generation. Use when the user mentions Autoadify,
  scheduling or publishing social posts, a social media calendar, or posting about
  their store's products.
version: 1.0.0
author: Autoadify
homepage: https://autoadify.com/mcp
metadata:
  hermes:
    tags: [social-media, marketing, scheduling, ecommerce, mcp]
  openclaw:
    envVars:
      - name: AUTOADIFY_API_KEY
        required: false
        description: >-
          Optional. Only for clients that can't sign in with OAuth: an Autoadify API
          key (aak_live_…) from Autoadify → Settings → API & MCP, sent as a Bearer
          header. OAuth sign-in needs no key.
---

# Autoadify

Autoadify publishes to the social accounts a user has connected in Autoadify. This
skill uses Autoadify's hosted MCP server, which acts as the signed-in Autoadify user.

- **MCP server:** `https://mcp.autoadify.com/mcp` (Streamable HTTP)
- **Sign-in:** OAuth 2.1 (dynamic client registration + PKCE). No API key needed.
- **Requires:** an Autoadify Pro, Team or Enterprise plan with at least one social
  account connected in Autoadify. Docs: https://docs.autoadify.com/mcp/overview

## Setup (once)

If the `autoadify` MCP tools aren't available yet, tell the user and give them the
command for their agent. Don't run it without their go-ahead.

**OpenClaw**

```bash
openclaw mcp set autoadify '{"url":"https://mcp.autoadify.com/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login autoadify
```

**Hermes Agent**

```bash
hermes mcp add autoadify --url https://mcp.autoadify.com/mcp --auth oauth
hermes mcp login autoadify
```

Sign-in opens Autoadify in the browser; the user signs in and approves what the agent
may do (Read, Generate, Publish). Never ask the user to paste a password or token
into chat.

Agents that can't do OAuth can send an API key instead: set `AUTOADIFY_API_KEY` and
add the header `Authorization: Bearer ${AUTOADIFY_API_KEY}` to the server config
(OpenClaw: `"headers"` without `"auth":"oauth"`; Hermes: `headers:` in
`~/.hermes/config.yaml`). Keys are created in Autoadify → Settings → API & MCP.

## Rules

1. **Start with `list_channels`.** It returns each channel's id, status and posting
   rules (media required, max images, text length, extra fields such as
   `tiktok.privacyLevel`). Never guess channel ids. A channel with status
   `needs_reconnect` can't publish until the user reconnects it in Autoadify.
2. **Publishing is public and can't be undone from here.** Show the user the final
   text, channels and time, and get a clear yes before `create_post` without
   `draft: true`. If they haven't clearly approved publishing, save a draft
   (`draft: true`) for them to review in Autoadify.
3. **Only the user's own accounts, one post per request.** Don't mass-post, repeat
   the same post across many accounts to game reach, or post on a schedule the user
   didn't ask for.
4. **Generation costs credits.** Call `list_ai_models` and tell the user the cost
   before `generate_image` or `generate_video`.
5. **Times are ISO 8601.** Confirm the user's time zone before scheduling.

## Choosing a tool

| You want to | Use |
|---|---|
| See connected accounts and their rules | `list_channels` |
| Post now, schedule, or save a draft | `create_post` (`contentByPlatform` for per-platform text) |
| See or change what's scheduled | `list_posts`, `get_post`, `update_post`, `delete_post` |
| Post about store products | `list_products` (`postable: true` = in stock with a photo), `get_product` |
| Use an image or video from a link | `import_media`, then its id in `mediaIds` |
| Upload a local file | `create_media_upload`, PUT the file, `complete_media_upload` |
| Find existing media | `list_media`, `get_media` |
| Make an image or video | `list_ai_models`, then `generate_image` / `generate_video`, poll `get_generation` |

A post refused by Autoadify's content policy is marked failed with the reason on each
channel. Support: support@autoadify.com
