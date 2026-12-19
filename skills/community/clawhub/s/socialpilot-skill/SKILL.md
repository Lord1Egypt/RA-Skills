---
name: socialpilot
description: Connect SocialPilot's official MCP server to OpenClaw and use it to manage social media - list accounts and client groups, draft, schedule and publish posts, handle approvals, and check what was delivered or failed. Use when the user mentions SocialPilot, social media scheduling, or wants to set up SocialPilot.
---

# SocialPilot for OpenClaw

Official SocialPilot connector. Server: `https://mcp.socialpilot.co/mcp` (Streamable HTTP, OAuth sign-in).

## Setup (first use only)

Do these steps in order. Stop and tell the user if any step fails.

1. Check whether SocialPilot is already configured:
   `openclaw mcp list`
2. If `socialpilot` is not listed, add it:
   `openclaw mcp set socialpilot '{"url":"https://mcp.socialpilot.co/mcp","transport":"streamable-http","auth":"oauth"}'`
3. Ask the user to sign in with their own SocialPilot account. Either:
   - Terminal: `openclaw mcp login socialpilot` and open the printed link, or
   - Control UI: Settings -> MCP -> socialpilot -> Sign in.
4. Verify the connection:
   `openclaw mcp doctor socialpilot --probe`
   It should list SocialPilot tools.
5. Tell the user to send one more message so the new tools load.

If a SocialPilot tool returns 401 / authentication refused, ask the user to run `openclaw mcp login socialpilot` again.

## How to work with SocialPilot

- Start by listing the user's accounts (and client groups for agencies) so you use the right account IDs. Never guess an account.
- For a post: confirm the text, the target accounts, and the date/time with timezone before scheduling.
- Check what is scheduled, delivered or failed with the monitoring tools instead of assuming a post went out.
- For teams using approvals, submit posts for approval rather than publishing directly, unless the user says otherwise.

## Safety rules

- Always get explicit confirmation before publishing, scheduling, editing or deleting posts.
- Never ask for, store, or print the user's SocialPilot password or API key in chat.
- Only act on accounts the user names or confirms.
