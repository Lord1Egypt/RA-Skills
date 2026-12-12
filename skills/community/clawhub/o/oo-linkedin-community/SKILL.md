---
name: oo-linkedin-community
description: "LinkedIn Community Management (linkedin.com). Use this skill for ANY LinkedIn Community Management request — reading, creating, updating, and deleting data. Whenever a task involves LinkedIn Community Management, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "LinkedIn Community Management"
  author: "OOMOL"
  version: "1.0.0"
  services: ["linkedin_community"]
  icon: "https://static.oomol.com/logo/third-party/linkedin_community.svg"
---

# LinkedIn Community Management

Operate **LinkedIn Community Management** through your OOMOL-connected account. This skill calls the `linkedin_community` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected LinkedIn Community Management. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "linkedin_community" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "linkedin_community" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `create_comment` — Create a top-level or nested comment as a member or organization. Set parentCommentUrn for replies while entityUrn identifies the original post/activity. Requires the actor's corresponding social_feed write permission. [write]
- `create_post` — Publish a member or organization post. Omit content for text; use content.article for links, content.media.id for an AVAILABLE image/video/document, or content.multiImage for multiple images. Supports native Posts API content and distribution fields. Organization posting requires w_organization_social; member posting requires w_member_social. Does not upload media. [write]
- `delete_comment` — Delete a comment. Supply actorUrn when deleting as an organization; omission uses the authenticated member. [destructive]
- `delete_post` — Delete a post or reshare by its original share or ugcPost URN using the current Posts API. [destructive]
- `get_current_member` — Read the authenticated member's basic profile and app-scoped person URN. Uses Community Management r_basicprofile, not OpenID Connect.
- `get_document` — Read document metadata and processing status. AVAILABLE means ready to publish; PROCESSING_FAILED is terminal. Access is checked against the media owner and this connection.
- `get_follower_count` — Read an organization's total follower count using networkSizes.
- `get_follower_statistics` — Read organization follower statistics. Omit timeRange for lifetime aggregates; supply timeRange and granularity for time buckets. LinkedIn determines available demographic breakdowns.
- `get_image` — Read image metadata and processing status. AVAILABLE means ready to publish; PROCESSING_FAILED is terminal. Image reads require a read-capable grant; a member-only w_member_social grant cannot read image status.
- `get_organization` — Retrieve an organization by its numeric ID, subject to the connected member's access.
- `get_page_statistics` — Read organization page statistics. Omit timeRange for lifetime aggregates; supply timeRange and granularity for time buckets. LinkedIn determines available demographic breakdowns.
- `get_post` — Read a post's content and metadata. Organization reads require r_organization_social; member reads require separately approved restricted r_member_social, which is not requested by default.
- `get_share_statistics` — Read organization share statistics. Omit timeRange for lifetime aggregates; supply timeRange and granularity for time buckets. Share statistics cover organic activity only; optionally filter shareUrns or ugcPostUrns. Time ranges cannot be combined with individual post filters. This endpoint does not support pagination.
- `get_video` — Read video metadata and processing status. AVAILABLE means ready to publish; PROCESSING_FAILED is terminal. Access is checked against the media owner and this connection.
- `list_comments` — List comments on a post or replies to a comment. Organization reads require r_organization_social_feed; member-feed reads require separately approved restricted permissions.
- `list_organization_access` — List the authenticated member's organization access records. Defaults to APPROVED relationships; use each organization URN with get_organization. A relationship does not guarantee every action is permitted.
- `list_posts` — List posts by member or organization author. Follow nextStart even when a page is short. Member reads require restricted r_member_social and are not enabled by default.
- `list_reactions` — List reactions on a post or comment with pagination. Organization reads require r_organization_social_feed; member-feed reads require separately approved restricted permissions.
- `upload_document` — Upload a document from a public URL, including initialization and binary transfer. Returns a mediaUrn for get_document; use its async result to wait for AVAILABLE before publishing. Does not publish a post. [write]
- `upload_image` — Upload an image from a public URL, including initialization and binary transfer. Returns a mediaUrn for get_image; use its async result to wait for AVAILABLE before publishing. Does not publish a post. [write]
- `upload_video` — Upload a video from a public URL, including initialization, multipart upload, and finalization. Returns a mediaUrn for get_video; use its async result to wait for AVAILABLE before publishing. Does not publish a post. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change LinkedIn Community Management state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — LinkedIn Community Management is not connected, or the connection expired or lacks a scope. Connect once (auth type: OAuth2) at:

  ```text
  https://console.oomol.com/connections/linkedin_community
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- LinkedIn Community Management homepage: https://www.linkedin.com
- API documentation: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/community-management-overview
