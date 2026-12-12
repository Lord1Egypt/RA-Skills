---
name: multigroupposter
description: Post to multiple Facebook groups at once - write the post, add photos or a video, publish now or on a schedule, and get the link in each group. Uses the Multigroup Poster remote MCP server and Chrome extension.
---

# Multigroup Poster: post to multiple Facebook groups

Use this when the user wants to share the same post in many of their own Facebook groups: a real estate listing, an item for sale, a local business offer or an event.

## Connect

1. Add the remote MCP server `https://mcp.multiplegroupposter.com/mcp` (Streamable HTTP, OAuth 2.1) to OpenClaw under `mcp.servers` as `multigroupposter`. The Cursor plugin configures this server automatically.
2. Sign in when asked. To look around first, choose **Try a demo account** on the sign-in page: sample group lists, nothing is posted.
3. Real posting needs the free Multigroup Poster Chrome extension, signed in, with Chrome open: https://multiplegroupposter.com

## What the agent can do

- List the user's saved group lists, or find their groups and save a new list.
- Write the post with the user and add photos or a video.
- Publish now, schedule it, or set it to repeat, after showing a summary (text, list, number of groups) and getting a clear yes.
- Report the link to the post in each group, which groups wait for admin approval, and why a group failed.

## Rules

- Never publish without the user's explicit confirmation of the summary.
- Posts go out from the user's own Chrome with their own Facebook account; the agent never sees their password.
- Each group's rules and Facebook's rules still apply.

Example: "Write a post about my open house on Saturday and send it to my real estate groups."

Docs: https://multiplegroupposter.com/ai-assistant/
