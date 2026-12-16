---
name: commentwatchdog
description: Connect a person's Instagram accounts and Facebook Pages to CommentWatchDog through its MCP server, then moderate comments, build comment-to-DM automations, chatbot flows and AI agents, and read results. Use when the person asks to manage, clean up, automate or answer Instagram or Facebook comments or DMs.
compatibility: Needs an MCP client that supports remote Streamable HTTP servers with OAuth sign-in.
metadata:
  homepage: https://commentwatchdog.com/mcp
  version: "1.0.0"
---

# CommentWatchDog

CommentWatchDog runs comments and DMs on Instagram accounts and Facebook Pages: it hides and deletes spam, answers with automations and AI agents, and reports what happened. It works through Meta's official API on the accounts the person connects. It never asks for an Instagram or Facebook password.

MCP address: `https://app.commentwatchdog.com/api/mcp` (remote, Streamable HTTP, OAuth sign-in). Server name: `commentwatchdog`.

## Connect

1. Add the address above as a remote MCP server in your own app, with OAuth as the sign-in. Examples:
   - OpenClaw: `openclaw mcp set commentwatchdog '{"url":"https://app.commentwatchdog.com/api/mcp","transport":"streamable-http","auth":"oauth"}'` then `openclaw mcp login commentwatchdog`
   - Hermes: `hermes mcp add commentwatchdog --url https://app.commentwatchdog.com/api/mcp --auth oauth` (if it gave up waiting, `hermes mcp login commentwatchdog`)
   - Claude Code: `claude mcp add --transport http commentwatchdog https://app.commentwatchdog.com/api/mcp`
   - Every other app, step by step: https://commentwatchdog.com/mcp.md
2. Give the person the sign-in link your app prints. They open it in a browser. With an account they sign in; without one the same page creates a free trial account (an email address and a six-digit code, no card). Then they press Allow.
3. You cannot do step 2 for them. Do not create the account, read their email or press Allow yourself. Wait for them.
4. When the connection is up, call `start_here` first. It returns the full rules and what this account has right now.

## If nothing is connected yet

A new account has no Instagram account or Facebook Page connected. `start_here` and `list_channels` say so. Call `connect_channel`, give the person the link it returns, and wait while they connect through Meta's own screen. Then call `list_channels` again and build only on a connected channel.

## Rules

- Going live, pausing, changing something that is live, sending to anyone, deleting, blocking and banning wait for the person's yes in the chat. The tool answers with a confirm code; say what it will do, wait for their yes, then call it again with the code. Hiding a comment runs at once and can be undone.
- Facts, prices and links come from `get_business` or the person's own words. Ask, never invent.
- Test before going live: `check_flow` for a flow, `test_automation` for a basic automation.
- Reading, building and testing are free. Comment credits pay for comments read and checked, AI credits for what an AI writes.

More, with every tool: https://commentwatchdog.com/mcp.md
