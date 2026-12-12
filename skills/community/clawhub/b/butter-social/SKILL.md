---
name: butter-social
description: Use Butter, the ultimate social media MCP, to repurpose clips and distribute them across many TikTok, Instagram, Threads, and X accounts.
version: 1.0.0
---

# Butter social ops

Use the Butter MCP at `https://mcp.hellobutter.io/mcp` for the signed-in workspace. Sign-in is Butter OAuth. There is no API key in this plugin. MCP works on any Butter plan, including Free. Posting and generation still follow that plan's quotas.

## When to use it

The user wants to repurpose clips into short-form variants, schedule or publish them across many TikTok, Instagram, Threads, or X accounts, read analytics, or run comment, DM, or phone automations. Start with reads. Do not publish, delete, or change settings until the user confirms that account and that action.

## First calls

1. `butter_whoami` — who is signed in.
2. `butter_list_clients` and `butter_list_accounts` — resolve names to ids.
3. `butter_get_account` — posting method, status, and goals before any write.

## What the tools do

- Variants and renders: `butter_generate`, `butter_render`, and `butter_repurpose_content` compose the user's clips and templates. They do not invent video with an image or video model. Poll status before claiming a file exists.
- Distribution: `butter_update_account_settings` sets per-type posting methods and goals. `butter_post_now` and `butter_api_post_now` publish to a live account and are irreversible. Pass `confirm: true` only after the user approves that specific post.
- Analytics: `butter_account_posting_progress`, `butter_account_insights`, `butter_client_insights`, and `butter_total_views` are reads.
- Automations: comment and DM tools save drafts until `butter_publish_account_automation` or `butter_resume_account_automation` with `confirmActivation: true`. Phone tools record a plan first; `butter_execute_phone_skill_request` and `butter_run_phone_automation` act on a device.

## Do not claim

A queued or running job is not a finished post. An error from a write is not success. The agent only sees this user's clients, accounts, folders, and content.
