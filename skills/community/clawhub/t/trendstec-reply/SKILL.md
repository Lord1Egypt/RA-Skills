---
name: trendstec-reply
description: Set up Trendstec Reply, an AI receptionist for a small business, through the Trendstec Reply MCP server. Use when the user asks to deploy or configure an AI chat bot, website chat, Telegram bot or AI receptionist for a business, to teach it from a website, set hours or answers, pull captured leads, or (agencies) set up Reply for a client. Slash command /deploy-trendstec-bot.
---

# Deploy a Trendstec Reply bot

Trendstec Reply answers a business's WhatsApp, Instagram, Facebook Messenger, Telegram and website chat from the business's own facts, and captures leads. This skill drives the hosted MCP server at https://trendstec.com/mcp.

## Before you start

1. The `trendstec-reply` MCP server must be connected. If its tools are missing, tell the user to create a key at https://trendstec.com/app/developers (free sign-up at https://trendstec.com/reply) and run:
   `claude mcp add --transport http trendstec-reply https://trendstec.com/mcp --header "Authorization: Bearer trk_..."`
2. Never ask the user to paste their key into the chat. It belongs in the MCP config.

## /deploy-trendstec-bot <website> [telegram token]

1. `get_status`: confirm the workspace, plan and channels. For an agency key and a new client, call `create_client` with the business name and website first, and use the returned `workspace` id in every later call.
2. `teach_from_website` with the website. Report how many facts were saved. If it warns that little was found, ask the user for a price list or FAQ and send it as `text`.
3. Ask for anything the site did not say: opening hours, time zone, the welcome message. Then `upsert_rules`. Only send facts the user gave or the site states. Never invent prices.
4. `setup_website_chat`, optionally with a greeting, up to 4 quick questions and the brand colour. Give the user the embed code and say to paste it before `</body>`.
5. If the user has a Telegram bot token from @BotFather, `connect_telegram`. Tokens are secrets: use one only when the user supplies it.
6. For WhatsApp, Instagram or Facebook, send the owner to https://trendstec.com/app/channels to connect them; they are live. For Google reviews, `draft_channel`, and say plainly it is waiting for Google's approval with no date promised.
7. `get_status` again and summarise: what is live, the embed code, AI replies left, and the dashboard link.

## Other requests

- "Show my leads": `list_leads` (filter by `stage` or `search`).
- "Upgrade": `create_checkout` returns a payment link. Give the link and let the user pay; never pay on their behalf.
- Agencies: `list_clients` for usage; `invite_owner` emails a client their own login.

## Errors

Every tool returns `error` and `message` on failure. `rate_limited` means wait; `too_many_trials` means an agency must upgrade a client before adding another; `telegram_refused` means the token is wrong or already used.
