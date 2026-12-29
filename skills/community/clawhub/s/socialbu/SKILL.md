---
name: socialbu
description: Schedule, publish, reply to, and delete social posts and comments through SocialBu. Use for connected accounts, drafts, publishing queues, inbox replies, analytics, automations, and social listening. For an unconnected content calendar or editorial plan, use social-media-calendar instead.
metadata:
  openclaw:
    homepage: https://socialbu.com/mcp-server
---

# Social Media Scheduler by SocialBu

Schedule and publish posts, manage your connected accounts and publishing queues, and review results through SocialBu. Use the MCP tools as the source of truth for the authenticated workspace and available capabilities.

## Connect

Connect the hosted MCP server at `https://socialbu.com/mcp` using Streamable HTTP and OAuth. Complete authorization in the user's browser on SocialBu. Keep passwords and access tokens out of chat and configuration files.

A SocialBu account is required. The Free plan includes basic MCP (connect accounts, create drafts or posts within Free limits). [Paid plans](https://socialbu.com/pricing) add monthly MCP credits.

## Establish context

- Call `get_current_user` when timezone, subscription, or identity affects the request.
- Call `list_accounts` or `search_accounts` when the destination account is not already identified by a valid ID.
- Use only accounts and teams returned for the authenticated user.
- Treat the runtime tool list as authoritative. Plans, permissions, account types, and connected networks can limit operations.

## Schedule social media posts

For a request such as "schedule these posts next week", read [references/publishing.md](references/publishing.md). Resolve the account and timezone, check existing scheduled posts, prepare each destination's content and media, and create only the posts the user authorized. Return their actual IDs, states, and local schedule times.

For a content calendar or draft plan before connecting an account, use the `social-media-calendar` skill.

## Choose the relevant workflow

- For drafts, scheduling, publishing, approvals, deletion, and media, read [references/publishing.md](references/publishing.md).
- For connected accounts, teams, reconnection, and custom queues, read [references/accounts-and-queues.md](references/accounts-and-queues.md).
- For performance reporting, read [references/analytics-and-ai.md](references/analytics-and-ai.md).
- For automations, curated content, and Listen streams or items, read [references/automation-curation-and-listen.md](references/automation-curation-and-listen.md).

## Operating rules

- Use `get_post_options` before creating or materially changing a post when network-specific options may apply.
- Interpret every scheduling timestamp as UTC in `Y-m-d H:i:s` format. Convert from the user's timezone when needed.
- Do not publish, send a reply, message, or comment, delete, disconnect an account, approve or reject a post, change an automation, create a workspace, move an account, assign an inbox conversation, or remove listening data unless the user's request authorizes that action.
- If the user already gave clear authorization and the target is unambiguous, proceed without asking them to repeat it.
- Verify the destination account, content, media, scheduled time, and requested post state before a consequential action.
- Return the actual SocialBu result. Never invent a post, account, metric, publish result, or successful mutation.
- Explain actionable API or permission errors without exposing tokens, signed upload URLs after use, or private account data unrelated to the request.
