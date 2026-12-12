---
name: oo-socialtap
description: "SocialTap (socialtap.dev). Use this skill for ANY SocialTap request — searching and reading data. Whenever a task involves SocialTap, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "SocialTap"
  author: "OOMOL"
  version: "1.0.0"
  services: ["socialtap"]
  icon: "https://static.oomol.com/logo/third-party/socialtap.svg"
---

# SocialTap

Operate **SocialTap** through your OOMOL-connected account. This skill calls the `socialtap` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected SocialTap. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "socialtap" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "socialtap" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `call_endpoint` — Call any SocialTap endpoint by its ID, such as tiktok.comments or youtube.search_posts, with that endpoint's parameters. The endpoints and their parameters are listed at https://socialtap.dev/docs/reference/.
- `get_account` — Get the SocialTap account the connected API key belongs to, with its credit balance. Free to call.
- `get_post` — Get a public post or video by link: its text, media, author and engagement counts.
- `get_profile` — Get a public profile by handle or link: name, biography, links, verification and follower counts, in the same fields on every platform.
- `get_transcript` — Get the timed transcript of a video, livestream or podcast episode by link, from the platform's captions or from speech-to-text when it has none.
- `list_comments` — List the public comments on a post or video, one page at a time. Each page is charged.
- `list_posts` — List the posts or videos a public profile has published, newest first on most platforms, one page at a time. Each page is charged.
- `search_ads` — Search a public ad library (Google requires a website domain or URL; other platforms use keywords): Meta's Ad Library (facebook), the TikTok Ad Library, the Google Ads Transparency Center or the LinkedIn Ad Library. Each page is charged.
- `search_posts` — Search a platform's public posts or videos by keyword, one page at a time. Each page is charged.

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change SocialTap state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — SocialTap is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/socialtap
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- SocialTap homepage: https://socialtap.dev
- API documentation: https://socialtap.dev/docs/
