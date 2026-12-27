---
name: linkdrop
description: Schedule social media posts across 9 platforms, build Instagram and Facebook (Messenger) flows that answer comments and messages, and edit Linkdrop link-in-bio pages using Linkdrop's MCP server or REST API. Use when the user wants to draft, schedule, publish, or measure social content, set up comment-to-DM automations, look up captured contacts, or update their Linkdrop page.
version: 1.0.0
license: MIT
homepage: https://linkdrop.bio
compatibility: Works with Linkdrop's Streamable HTTP MCP server (https://linkdrop.bio/mcp) or REST API v1 (https://linkdrop.bio/api/v1) using curl and LINKDROP_API_KEY.
metadata:
  openclaw:
    emoji: "💧"
    primaryEnv: LINKDROP_API_KEY
    requires:
      env:
        - LINKDROP_API_KEY
      bins:
        - curl
---

# Linkdrop

Linkdrop has three products: **Schedule** (social posts across 9 platforms), **Flows** (Instagram and Facebook Messenger conversations), and **Pages** (link-in-bio pages with custom domains and QR codes).

For detailed request JSON examples, media upload flows, complete per-platform format/settings rules, and error code tables, read [`references/api-reference.md`](references/api-reference.md).

## Connect

**MCP server** (use this if available): `https://linkdrop.bio/mcp`, over Streamable HTTP. Sign in with OAuth (auto-discovered by MCP clients) or send a Bearer API key. The server also exposes `linkdrop://guide`, `linkdrop://flows/schema`, and `linkdrop://flows/examples`.

**REST API:** `https://linkdrop.bio/api/v1`, JSON in and out:

```sh
curl https://linkdrop.bio/api/v1/schedule/accounts \
  -H "Authorization: Bearer $LINKDROP_API_KEY"
```

- Create a key in [Linkdrop](https://linkdrop.bio/dashboard) under **Schedule → Agents & API**. Each key belongs to one workspace with chosen scopes: `schedule`, `flows`, and `pages` (`:read` or `:write`).
- Never print, log, or commit an API key.
- Rate limits: 120 reads and 40 writes per minute per key (or 100 MCP requests per minute).

## Rules

### Everywhere
- **Look IDs up; never guess them.** Accounts, sets, flows, files, pages, and components each have a list endpoint.
- **Draft when in doubt.** When asked to prepare or suggest something, save a draft and say what is ready. Publish, schedule, or put live only what the user explicitly asked to ship.
- **Creating is safe to repeat.** Send a client-generated UUID as `id` with `schedule_create_post`, `flows_create`, and `flows_create_quick`. If a request times out, retrying returns the existing record with `alreadyCreated: true`.
- **Read the answer.** Check `warnings`, `warning`, `publishWarning`, and `ignored` and report anything important to the user.
- **Strict fields.** Unknown fields are refused by name, never silently dropped.

### Posts (Schedule)
- Send `profileIds` or `setId`, never both. Post only to the accounts the user named. Accounts with `needsReconnect` or `switchedOff` cannot be posted to.
- `timing` is `"draft"` (default), `"later"` with `scheduledAt`, or `"now"`. A `scheduledAt` on a `"draft"` is only a plan.
- **Times without an offset use the workspace's timezone** (`2026-12-24T09:00`), returned in `timeZone`. If the workspace has none configured, include an offset.
- Per-account caption, format, settings, and `flowId` go in `targets[profileId]`. Leave `format` out to infer it from the attached media.
- **URLs in Instagram or TikTok captions are not clickable.** Use a flow or "link in bio" there. Put clickable links in Facebook, LinkedIn, X, Threads, Bluesky, and YouTube captions, or Pinterest's `settings.link`.
- **"Comment GUIDE" belongs only on Instagram and Facebook posts that have a matching flow** (`targets[profileId].flowId`). Keep comment-trigger CTAs out of shared captions going to other platforms.
- A draft warning with `blocking: true` must be fixed before the post can go out.
- **Do not resend a `publishing` post.** Linkdrop reconciles uncertain platform responses automatically for a few minutes.
- If a post enters `may_have_published`, ask the user to verify on that account before omitting it or retrying with `confirmResend: true`.
- Deleting a live post does not remove it from the social platform; `recordOnly: true` removes only Linkdrop's record.
- Images are resized to fit each platform. **Videos are not transcoded:** use MP4 for LinkedIn and Bluesky (both refuse MOV).
- Posting to TikTok or YouTube counts as the account owner agreeing to TikTok's Music Usage Confirmation (and Branded Content Policy for branded content) and YouTube's Terms of Service.

### Flows (Instagram & Facebook Messenger)
- Flows run on **Instagram Professional** accounts and **Facebook Pages (Messenger)**. For "comment a word, get a link", use `flows_create_quick`.
- **Specify which post triggers it.** `post` is an ID from `flows_list_posts`, `"next_post"`, or `"next_reel"`. Omitting `post` leaves it as `"scheduled"` until attached via `targets[profileId].flowId` on a scheduled post.
- Keywords match the entire comment or message (case-insensitive): `"GUIDE please"` does not match `GUIDE`.
- For custom multi-step flows, read `flows_get_schema` and a recipe from `flows_get_examples`, call `flows_validate` until `valid: true`, then call `flows_create`.
- `story_reply`, `story_mention`, `live_comment_keyword`, and `follower_check` are Instagram-only. On Facebook Pages, `comment_keyword` covers posts, Reels, and Live comments, and `dm_keyword` covers Messenger messages.
- Loops are allowed only when the path waits for a reply (`ask`), has an exit, and does not loop back to the first private reply to a comment.
- **`definition` replaces the whole flow.** Start from `flows_get` and pass its `versionId` and `revision`. On `flow_changed`, re-read before retrying.
- **Editing a live flow changes only its draft.** Call `flows_publish` with `publishDraft: true` to push edits live; people already inside finish the version they started.
- A paused flow has `status: "draft"` and a `publishedVersionId`. Live flows with no activity for 30 days stop automatically unless configured otherwise.
- Message attachments come from `flows_list_resources` (uploaded in Linkdrop).
- Contacts hold real personal data; read only what the task needs. In `flows_update_contact`, `null` clears a field.

### Pages
- Edits update the draft. `publish: true` or `pages_publish` publishes the **entire** draft, including teammates' changes.
- Always pass the latest `draftVersion` as `expectedDraftVersion`. On `conflict`, re-read with `pages_get` and retry.
- **Arrays replace the whole list.** Return every existing item with its `id` so click analytics stay intact.
- Call `pages_get_component_schema` before adding a component and replace all placeholder text (`sampleContent: true` blocks publishing).
- Images and downloadable files cannot be uploaded via API; the owner adds them in Linkdrop.
- Share a page using its `canonicalUrl` (which reflects its custom domain when configured).

## Tools & Endpoints

REST paths append to `https://linkdrop.bio/api/v1`. Body fields match MCP tool arguments minus path IDs.

### Schedule
| Action | MCP Tool | REST Endpoint |
| --- | --- | --- |
| List accounts & Pinterest boards | `schedule_list_accounts` | `GET /schedule/accounts` |
| List saved sets | `schedule_list_sets` | `GET /schedule/sets` |
| List media library | `schedule_list_media` | `GET /schedule/media` |
| Upload media (URL / base64) | `schedule_upload_media` | `POST /schedule/media` |
| Start multipart upload (≤ 128 MB) | `schedule_start_media_upload` | `POST /schedule/media/upload-url` |
| Finish multipart upload | `schedule_complete_media_upload` | `PUT /schedule/media/upload-url` |
| List posts | `schedule_list_posts` | `GET /schedule/posts` |
| Get one post & results | `schedule_get_post` | `GET /schedule/posts/:id` |
| Create post | `schedule_create_post` | `POST /schedule/posts` |
| Update post | `schedule_update_post` | `PATCH /schedule/posts/:id` |
| Delete post | `schedule_delete_post` | `DELETE /schedule/posts/:id` |
| Post & account analytics | `schedule_get_analytics` | `GET /schedule/analytics` |
| Best posting times | `schedule_get_best_times` | `GET /schedule/best-times` |

### Flows
| Action | MCP Tool | REST Endpoint |
| --- | --- | --- |
| List IG & Facebook Page connections | `flows_list_connections` | `GET /flows/connections` |
| Read schema & channel limits | `flows_get_schema` | `GET /flows/schema` |
| Read validated recipes | `flows_get_examples` | `GET /flows/examples` |
| List recent posts/Reels | `flows_list_posts` | `GET /flows/posts` |
| List message files/resources | `flows_list_resources` | `GET /flows/resources` |
| Validate a definition | `flows_validate` | `POST /flows/validate` |
| List flows | `flows_list` | `GET /flows` |
| Get full flow | `flows_get` | `GET /flows/:id` |
| Create quick flow | `flows_create_quick` | `POST /flows/quick` |
| Create custom flow | `flows_create` | `POST /flows` |
| Update flow draft | `flows_update` | `PATCH /flows/:id` |
| Publish flow / draft | `flows_publish` | `POST /flows/:id/publish` |
| Pause flow | `flows_pause` | `POST /flows/:id/pause` |
| Delete unused draft | *(REST only)* | `DELETE /flows/:id` |
| List contacts | `flows_list_contacts` | `GET /flows/contacts` |
| List contact tags | `flows_list_contact_tags` | `GET /flows/contacts/catalog` |
| Get one contact | `flows_get_contact` | `GET /flows/contacts/:id` |
| Update contact | `flows_update_contact` | `PATCH /flows/contacts/:id` |
| Flow analytics | `flows_get_analytics` | `GET /flows/analytics` |

### Pages
| Action | MCP Tool | REST Endpoint |
| --- | --- | --- |
| List pages | `pages_list` | `GET /pages` |
| Get full page | `pages_get` | `GET /pages/:id` |
| Component schema | `pages_get_component_schema` | `GET /pages/components` |
| Add component | `pages_add_component` | `POST /pages/:id/components` |
| Update component | `pages_update_component` | `PATCH /pages/:id/components/:componentId` |
| Remove component | `pages_remove_component` | `DELETE /pages/:id/components/:componentId` |
| Reorder components | `pages_reorder_components` | `POST /pages/:id/components/reorder` |
| Publish page draft | `pages_publish` | `POST /pages/:id/publish` |
| Page analytics | `pages_get_analytics` | `GET /pages/:id/analytics` |

## Cross-Product Launch Workflow

*"Launch my guide on Tuesday: post it on Instagram, send it to whoever comments GUIDE, and put it on my page."*

1. Call `flows_list_connections` and `schedule_list_accounts` for account IDs, and `schedule_get_best_times` to choose a Tuesday slot.
2. Call `flows_create_quick` with keyword `GUIDE` and omit `post` so the scheduled post triggers it.
3. Call `schedule_create_post` with `timing: "later"` and the flow ID in `targets[profileId].flowId`.
4. Call `pages_get`, then `pages_update_component` or `pages_add_component` to add the guide link.
5. Report the scheduled time, trigger keyword, page `canonicalUrl`, any warnings, and anything still in draft.

## Only in Linkdrop Dashboard

Connecting social accounts, creating sets, setting the workspace timezone, creating or deleting a page, editing a page's handle/domain/theme, uploading page images or flow files, replying in the inbox, deleting library files, and managing plans happen at https://linkdrop.bio/dashboard.

## Detailed Reference

Load [`references/api-reference.md`](references/api-reference.md) when you need exact payload shapes, multipart upload steps, per-platform formats and settings (all 9 platforms + Instagram `tagPlaces`), or error code recovery actions.
