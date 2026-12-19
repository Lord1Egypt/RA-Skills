---
name: hailbell
description: Read and answer app support chats and store reviews, see bug issues, and plan push notifications with Hailbell.
version: 1.0.0
---

# Hailbell

Hailbell is in-app support chat and push notifications for iOS, Android and web apps. Its tools come from Hailbell's hosted MCP server, `https://api.hailbell.com/mcp`.

## Connect

If no Hailbell tools (such as `list_apps`) are available, the server is not connected yet. Tell the user to run one of these, then sign in to Hailbell in the browser window that opens and pick the account. Only an account's owner or admins can connect.

- Hermes Agent: `hermes mcp add hailbell --url https://api.hailbell.com/mcp --auth oauth`
- OpenClaw: `openclaw mcp add hailbell --url https://api.hailbell.com/mcp --transport streamable-http --auth oauth`, then `openclaw mcp login hailbell`

No API key is needed, and never ask the user for one.

## Work with it

1. Call `get_account` to see which Hailbell account you are signed in to and its plan.
2. Call `list_apps` to see the account's apps. Each platform (iOS, Android, web) has its own App ID; use it in the calls below.
3. Then do what the person asked:
   - Support: `list_conversations` lists open chats, and `get_conversation` reads one. Draft a reply for a teammate to send unless the person asks you to send it.
   - Reviews: `list_reviews` reads App Store and Google Play reviews.
   - Bugs: `list_issues` and `get_issue` show issues the team linked chats to.
   - Pushes: call `get_context` for the app first (local time, occasions, limits), then `preview_notification` to show who a message reaches and what it says. Call `send_notification` only after the person has seen the preview and said yes.

Push keys, payment providers, Discord, Slack and the plan are set by the account owner in the Hailbell dashboard, not here.
