---
name: autoreels
description: Create and manage AutoReels faceless video series that post automatically to TikTok, YouTube, Instagram, Facebook, Bluesky, Telegram or X. Use when the user wants to start, pause, check or fix an automated short-video channel ("post a scary story video to my TikTok every day").
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - npx
    primaryEnv: AUTOREELS_API_KEY
    envVars:
      - name: AUTOREELS_API_KEY
        required: false
        description: AutoReels API key (starts with ar_live_), made at https://autoreels.ai/app/mcp. Not needed if you ran "npx autoreels login".
    homepage: https://autoreels.ai/ai-assistants
---

# AutoReels

AutoReels makes faceless short videos with AI (script, voice-over, images, captions) and posts them on a schedule. A **series** is one topic + voice + image style + language + length, posting to one connected account. How often it posts comes from the user's plan.

## Setup

The user makes an API key at https://autoreels.ai/app/mcp. Then either:

- set `AUTOREELS_API_KEY=ar_live_...`, or
- run `npx autoreels login <key>` once.

Never ask the user for a social media password.

An AutoReels account is required. Creating series needs a paid AutoReels plan (https://autoreels.ai/pricing); the skill itself is free.

`npx autoreels` downloads and runs the `autoreels` package from npm. `npx autoreels login` saves the key on this computer. Never print the key.

Creating or resuming a series starts public posting. Always show the user what will be posted and where, and wait for a yes first.

## Commands

Every command takes `--json` for machine-readable output and `--help` for details.

| Goal | Command |
|---|---|
| Valid topics, voices, styles, languages, lengths | `npx autoreels options` |
| Connected accounts and their ids | `npx autoreels accounts` |
| Link for the user to connect an account | `npx autoreels connect <tiktok\|youtube\|facebook\|instagram\|bluesky\|telegram\|x>` |
| List series | `npx autoreels series` |
| One series + latest videos | `npx autoreels series get <id>` |
| Create a series | `npx autoreels series create --topic "<text>" --voice <v> --style <s> --language <l> --length <len> [--account <id>] [--ratio <r>] [--frequency 1/day]` |
| Pause / resume | `npx autoreels series pause <id>` / `npx autoreels series resume <id>` |
| Videos (failed ones include the reason and fix) | `npx autoreels videos [--series <id>] [--status queued\|posted\|failed\|all]` |
| Plan, billing, series used / limit | `npx autoreels plan` |
| Upgrade link (the user pays on the page) | `npx autoreels upgrade <starter\|daily\|hardcore> [--billing month\|year]` |

Exit codes: 0 ok · 1 refused or failed (the message says why, e.g. plan limit plus an upgrade link) · 2 wrong usage · 3 key missing or invalid · 4 AutoReels unreachable.

## How to set up a series

1. Run `npx autoreels options --json` and `npx autoreels accounts --json`.
2. If the platform the user wants isn't connected, run `npx autoreels connect <platform>`. Give the user the link, and wait until they say it's done.
3. Confirm topic, voice, style, language and length with the user, then run `series create` using the `value` fields from `options`.
   - Without `--account`, the videos are emailed to the user instead of posted.
   - Facebook accounts: `--target <page or instagram id>` picks the Page or Instagram account.
4. If it fails because of the plan, show the user the message and `upgrade_url`. Never try to pay.

## Without the CLI (MCP)

Remote MCP server: `https://autoreels.ai/mcp` (Streamable HTTP). It has the same actions as tools: `list_options`, `list_connected_accounts`, `get_connect_account_link`, `list_series`, `get_series`, `create_series`, `pause_series`, `resume_series`, `list_videos`, `get_plan_and_usage`, `get_upgrade_link`.

To authenticate, use any one of:
- `Authorization: Bearer <key>`
- `https://autoreels.ai/mcp?key=<key>`
- OAuth sign-in, which ChatGPT and Claude do by themselves

Claude Code:

```
claude mcp add --transport http autoreels https://autoreels.ai/mcp --header "Authorization: Bearer $AUTOREELS_API_KEY"
```
