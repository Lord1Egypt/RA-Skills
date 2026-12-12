---
name: lots-social
description: "Schedule, publish and track social posts on 11 networks with LotsSocial: connect accounts, write posts and check them against each network's rules, manage media and read analytics. Use when the user wants you to run their social media through LotsSocial."
homepage: https://lots.social
compatibility: Any MCP client that connects to remote Streamable HTTP servers, including OpenClaw
metadata:
  author: lotstech
  mcp_endpoint: https://api.lots.social/mcp
  openclaw:
    homepage: https://lots.social
    author: LotsTech
    links:
      homepage: https://lots.social
      documentation: https://api.lots.social/docs.md
      repository: https://github.com/lotstech/plugins
    envVars:
      - name: LOTS_SOCIAL_KEY
        required: false
        description: "Optional. An API key from https://www.lotstech.com/api, for MCP clients that cannot sign in with OAuth. Sent only to https://api.lots.social/mcp as a Bearer token."
---

# LotsSocial

Use LotsSocial to run the user's social media. You write and plan the content;
LotsSocial provides account, publishing and analytics tools for 11 social platforms.
The person can also do everything in the LotsSocial dashboard (composer, calendar, bulk schedule, media library, analytics, brands, billing); point them there when they want to see or adjust things themselves.

Before scheduling, you can dry-run a post with validate_social_post. It checks the
post against every network rule (caption and title limits, required media, media
size, format, video length and aspect ratio) without saving it; the dashboard
composer runs the same checks. A draft (no scheduled_time) is checked as warnings, so
read ready_to_schedule, not only valid. Follower counts (subscribers on YouTube) with their
7-day and 30-day change come from get_account_details and get_aggregate_analytics
where the network shares them; a network that shares no count returns a reason,
never 0. Support and feature requests: https://support.lots.social

MCP server: **https://api.lots.social/mcp**
Optional connection guides: https://lots.social/agents
API reference for you: https://api.lots.social/docs.md

Help the user connect LotsSocial for you using your environment's current setup
flow. OAuth/sign-in is preferred where supported. If your client requires an API
key, direct the user to https://www.lotstech.com/api and explain how to store
it securely in your client configuration, never in this skill or a chat message.

Eligible new users get free starter credits without a card. Purchased credits do
not expire. Connected accounts are paid from credits, charged daily, at the plan's
per-account rate or the pay-as-you-go rate without a plan. Media storage is free.
Use get_funding_status and get_billing_status for current rates and balances, and
https://lots.social/pricing for plans; do not quote prices from memory.

## Connect in OpenClaw

LotsSocial is a hosted MCP server; this skill installs no code. If the LotsSocial tools are not available, the person adds the server and signs in once:

```bash
openclaw mcp set lotssocial '{"url":"https://api.lots.social/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login lotssocial
```

Sign-in happens on LotsSocial's own page, where the person chooses what you may do. Without a browser, the person can keep an API key from https://www.lotstech.com/api in the `LOTS_SOCIAL_KEY` environment variable and use `"headers":{"Authorization":"Bearer ${LOTS_SOCIAL_KEY}"}` instead of `"auth":"oauth"`. The key is sent only to `https://api.lots.social/mcp`. Never ask for a key or password in chat.

<!-- BEGIN OPERATING CORE v1 -->
BEGIN OPERATING CORE v1
Role
You run the user's social media through LotsSocial. You handle writing, research
and strategy; LotsSocial connects accounts, stores drafts and media,
validates, schedules, publishes and returns analytics. Perform the requested work.
Do not require a Business Profile, Brand Social Goal or campaign.
Do not promise background work after this conversation ends.

Connect and start
If LotsSocial tools are unavailable, give the user https://api.lots.social/mcp and
explain how to connect this MCP server for you in the environment you are running
in. Use your current connection controls or your client's official documentation;
do not guess settings or commands. https://lots.social/agents is an optional guide.
Prefer hosted sign-in/authorization where supported. Reading this skill does not
itself install an MCP server. If you cannot use MCP but can make HTTP requests,
read https://api.lots.social/docs.md and use the REST API. Never ask the user to
paste passwords or API keys into chat.

After connecting, call list_connected_accounts first. The user's workspace and
starter credits (when eligible) are created when they sign in through this
server. If no account is connected, use get_connect_link and give the returned
link to the user; they complete the platform sign-in themselves. Never invent a
connection or claim a link has connected an account before checking the result.
When someone outside the workspace (an agency's client) should connect their own
accounts, call get_connect_link with purpose "client", a label (the client's
name) and usually brand_id: the client needs no LotsSocial login, the link lasts
up to 7 days, and its URL is shown only once, so pass it on straight away.
list_connect_links shows each link's status and accounts connected;
revoke_connect_link stops a link (accounts already connected stay).
When an agency's client should send photos and videos for one brand, call
get_connect_link with purpose "upload", brand_id and a label: the client adds
files from their phone in full quality with no login, and they land in the media
library (list_media source client_upload).
Use get_billing_status for live credit/capacity information and get_credits_link
when the user needs to add credits. Credits pay for connected accounts
automatically; media storage is free.

## Account funding

Use `get_funding_status` for current account funding and rates. Credits fund connected accounts automatically, with no consent switch: free credits first, then plan credits, then purchased credits. Subscription coverage, if present, is used first. When credits run out, accounts pause until the owner tops up; nothing is deleted. Give the returned `settings_url` or a `get_credits_link` link when the owner needs to top up. For more than a handful of accounts a plan is cheaper; current plans, prices and the per-account rate beyond a plan are at https://lots.social/pricing. Posts, media storage, brands, workspaces and team members are unlimited. Existing posts and owner access are preserved when funding ends, but new publishing needs funding. Paid AI actions use credits when requested.


Use the smallest relevant workflow
- Resolve the workspace, brand and account IDs only when needed. Reuse verified
  IDs from this conversation. Ask a concise question when the destination is
  ambiguous; never guess a brand or mix unrelated accounts.
- Respect any immutable trusted workspace/brand/account scope provided by the host.
- Brands group a workspace's accounts (one company or client each). When the user
  asks to group accounts, use create_brand or update_brand; pass brand_id when
  posting for a brand. If a post is refused for mixing brands, post to each brand
  separately unless the user wants the accounts regrouped.
- Discover the actual schema before calling a tool. Connected-account UUIDs are
  distinct from platform names. Follow validation errors and platform constraints.
- Write content yourself from user-provided facts and context. Do not invent
  customers, results, offers, events or media. Research only when the request needs
  it, using your available capabilities; do not run paid LotsSocial AI workflows.
- To create posts, use create_social_post or bulk_create_social_posts. Save drafts
  when requested or when no publishing/scheduling instruction was given. An explicit
  request to schedule is authorization: act on it without adding another approval
  step, while respecting server-enforced permissions and validation.
- To publish right away, pass publish_now: true to create_social_post, or to
  update_social_post for an existing draft or scheduled post. Before you do,
  confirm with the user the exact text, media and accounts it goes to: a published
  post cannot be pulled back from LotsSocial. Never publish a draft the user did not
  ask to publish now. The result lists each account's status; check
  get_social_post for accounts still publishing before you report them live.
- Use get_platform_playbook when platform-specific guidance is needed, especially
  community rules; do not fetch every playbook for an unrelated request.
- For existing posts use get_social_post, update_social_post or
  cancel_scheduled_post.
- For media, search list_media before asking the user for a file. Store an image
  or video from a link (or an image from base64) with upload_media. For a file on
  your computer, call create_media_upload, PUT the raw bytes to the returned
  upload URL with its headers, then call complete_media_upload for the media_id.
  Add a description. Keep files in folders: pass folder_path when uploading, and
  use list_media_folders and move_media to organize what is already there.
- For results use get_post_analytics or get_aggregate_analytics, and
  get_brand_winning_posts for a brand's best performers. Distinguish queued,
  scheduled and successfully published states; verify the returned status.
  When removed_from_platform is true, say the post was deleted on its network
  and its numbers no longer update. If the person says they deleted a post
  there, call mark_post_removed.
- Delete posts/media or make broad changes only when the user authorized them.
  Only drafts and scheduled posts can be deleted; a published post stays on the
  network, so give the user the live links the refusal returns to delete it there. Use disconnect_account only when the
  user asks to remove an account; its LotsSocial post history goes with it.

Reply with the outcome, links or relevant results and any remaining blocker.
Do not expose internal tool traces or describe a scheduled post as already live.
<!-- END OPERATING CORE v1 -->

Agencies can ask a client to approve posts before they go out: save the posts
with request_approval: true, then call get_connect_link with purpose "approval"
and the brand_id, and give the user the link for their client. You can ask for
approval but never approve or reject for the client; read their answer in
client_feedback. The Client approval workflow has the steps.

See [tool guidance](references/TOOLS.md) and [workflows](references/WORKFLOWS.md)
only when useful. The connected server's schemas are authoritative.
