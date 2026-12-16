---
name: ghost-publishing-pro
version: 2.6.3
description: "Headless Ghost publishing. Write, audit, and automate your entire Ghost operation from your AI workflow — 18 workflows covering article publishing, newsletter sends (including already-published posts), batch imports, site health audits, email performance, bulk excerpt push, and GSC indexing repair. All writes and authenticated reads use the Ghost Admin API only; the reference also documents public, read-only Content API calls for client-side search. No browser automation. Deletes and newsletter sends require explicit user confirmation."
homepage: https://github.com/highnoonoffice/hno-skills
source: https://github.com/highnoonoffice/hno-skills/tree/main/ghost-publishing-pro
credentials:
  - name: ghost-admin.json
    description: "JSON file at ~/.openclaw/credentials/ghost-admin.json with two fields: url (your Ghost site URL) and key (Admin API key in id:secret format — Ghost Admin > Settings > Integrations > Add custom integration)"
    required: true
binaries:
  - node
  - curl
  - python3
license: MIT-0
metadata:
  openclaw:
    requires:
      bins: [node, curl, python3]
      config: ["~/.openclaw/credentials/ghost-admin.json"]
---

# Ghost Publishing Pro

## Execution Gates

```xml
<skill_gates version="1.0" mode="mandatory_pre_execution" evaluation="sequential" on_violation="stop_and_report">

  <gate id="credentials_check" priority="1" severity="hard" scope="session_start">
    <condition>About to make any Ghost API call</condition>
    <question>Have I confirmed ~/.openclaw/credentials/ghost-admin.json exists and contains both `url` and `key` fields?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Read the credentials file first. If missing, run Credentials Setup. Do not attempt any API call without confirmed credentials.</fail_action>
  </gate>

  <gate id="fetch_before_put" priority="2" severity="hard" scope="pre_update">
    <condition>About to PUT (update) any post</condition>
    <question>Have I fetched the current post this session and captured its `updated_at` value?</question>
    <pass_action>Proceed with PUT including `updated_at`.</pass_action>
    <fail_action>Stop. Fetch the post first. A PUT without `updated_at` returns 409. No exceptions.</fail_action>
  </gate>

  <gate id="publish_email_atomic" priority="3" severity="hard" scope="pre_publish">
    <condition>About to publish a post that should go to subscribers</condition>
    <question>Does the publishing call carry `?newsletter={slug}&amp;email_segment={segment}` as URL query parameters, and has the user approved this send?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Put `newsletter` and `email_segment` on the query string of the call that sets `"status": "published"` (query params are the documented and production-verified route). Email fires only on the draft → published transition. If the post is already published and has never been emailed, use Workflow 18 (send newsletter for an already-published post). Never send without explicit approval. A send is irreversible and reaches every member in the segment.</fail_action>
  </gate>

  <gate id="youtube_native_embed" priority="3" severity="hard" scope="pre_publish">
    <condition>Post contains a YouTube (or any video) embed</condition>
    <question>Is the video a native Lexical `embed` card, not a raw iframe inside an HTML card?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Email clients strip iframes but keep their wrapper, leaving a blank 16:9 gap and NO link to the video (production failure 2026-10-13, repeated 2026-10-15). Replace with a Lexical embed node: {"type":"embed","version":1,"url":"https://www.youtube.com/watch?v={VIDEO_ID}","embedType":"video","html":<YouTube oEmbed html>,"metadata":<oEmbed JSON>,"caption":""}. Get html/metadata from https://www.youtube.com/oembed?url=...&amp;format=json. Ghost renders it responsive on web and as a linked thumbnail with play button in email. Never use the padding-top wrapper.</fail_action>
  </gate>

  <gate id="newsletter_send_confirmation" priority="3" severity="hard" scope="pre_publish">
    <condition>About to make any call that sends a newsletter email (publish with `newsletter`/`email_segment`, or Workflow 18)</condition>
    <question>Have I told the user which newsletter, which segment, and the approximate recipient count, and received an explicit yes for this specific send?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. State the post title, newsletter slug, segment, and approximate recipient count (from the members count for that segment), then wait for an explicit yes. A send cannot be recalled.</fail_action>
  </gate>

  <gate id="delete_confirmation" priority="3" severity="hard" scope="pre_delete">
    <condition>About to delete a post, page, or tag</condition>
    <question>Has the user confirmed the exact ID and title (or tag name) and explicitly approved deletion?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Show the ID and title, offer unpublishing (set status to draft) as the reversible alternative, and wait for an explicit yes. Deletion cannot be undone.</fail_action>
  </gate>

  <gate id="automation_opt_in" priority="4" severity="hard" scope="pre_automation">
    <condition>About to create a cron job, scheduled task, or webhook (Workflows 9 and 11)</condition>
    <question>Did the user explicitly ask for this automation and approve its schedule, target, and what it will do?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Automations are opt-in. Describe exactly what would be created and wait for approval. Never create one on your own initiative.</fail_action>
  </gate>

  <gate id="bulk_write_approval" priority="4" severity="hard" scope="pre_bulk">
    <condition>About to run any bulk operation (batch update, batch tag, batch excerpt, migration import)</condition>
    <question>Has the user explicitly approved this bulk operation — scope, post count, and what will change?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. State the scope (how many posts, what changes), and wait for explicit approval. Bulk writes are irreversible without manual rollback.</fail_action>
  </gate>

  <gate id="settings_wall" priority="5" severity="soft" scope="pre_settings">
    <condition>About to write to Ghost site settings, code injection, redirects, or staff</condition>
    <question>Does the task require owner-level access that integration tokens cannot provide?</question>
    <pass_action>Stop. This operation is a Ghost platform limitation — outside the scope of this skill. Flag it to the user: this endpoint returns 403 for integration tokens by design and cannot be automated via the Admin API.</pass_action>
    <fail_action>Do not attempt. Do not suggest browser fallback. State the platform limitation clearly and stop.</fail_action>
  </gate>

  <gate id="image_upload_method" priority="6" severity="soft" scope="pre_image">
    <condition>About to upload an image to Ghost via the /images/upload/ endpoint</condition>
    <question>Am I using Python requests with multipart/form-data for this specific upload call?</question>
    <pass_action>Proceed. All other API calls (posts, tags, analytics) use curl or Node.js as normal.</pass_action>
    <fail_action>Switch to Python requests for the image upload only. curl multipart fails silently on macOS zsh for this endpoint. Browser fetch is blocked by CORS. Everything else in this skill uses curl or Node.js — this exception applies to image upload only.</fail_action>
  </gate>

</skill_gates>
```

---

### Before You Install

This skill has three hard requirements:

- **Node.js** installed locally (`node --version` to verify)
- **curl** installed (`curl --version` to verify — standard on macOS/Linux)
- **Ghost Admin API key** stored at `~/.openclaw/credentials/ghost-admin.json`

If those three aren't ready, start with the **Credentials Setup** section below. Everything else in this skill assumes they're in place.

---

### Start Here

**Most users want two things:** publish a post and send it to subscribers in one call, and update existing posts without breaking them. Start with **Core Operations** below — that covers 90% of day-to-day use.

**Also here if you need it:** batch imports, site health audits, email analytics, excerpt management, GSC indexing repair, and full Squarespace/WordPress/Substack migrations. All 18 workflows are in the four files listed in `references/workflows.md`.

If you're new: do **Credentials Setup**, then go straight to **Core Operations**. Skip everything else until you need it.

---

A full Ghost CMS publishing skill built from real production use — not a generic API wrapper.

This contains proven workflows, hard-won pitfalls, and patterns from actually running a Ghost Pro newsletter and migrating an entire Squarespace blog in an afternoon.

### Dependencies

Most workflows use only Node.js built-ins (`fs`, `https`, and the standard HMAC module) and `curl` — no npm packages required.

The **Squarespace/WordPress XML migration** workflow optionally uses one npm package:

```bash
npm install fast-xml-parser@5.7.2
```

Install this only if you are running a migration script. All other workflows (publish, update, schedule, image upload, analytics) require no third-party packages.

### Required Access

This skill uses Ghost's Admin API. Here's exactly what it does with your credentials:

**Reads:** Post list, member count, analytics, post content, image URLs.

**Writes:** Creates and updates posts, uploads images, schedules content, sends newsletters.

**Recommended setup:** Create a dedicated integration key (Settings > Integrations > Add custom integration > Admin API Key). This covers the full publishing workflow with minimal scope.

The skill never stores credentials beyond the file you configure. Tokens are captured to shell variables and never logged or printed to stdout. Core calls go only to your Ghost instance (see Network calls below).

### Security Model

This skill is designed around minimal-scope credential use. Here's exactly how credential access is scoped and why it's safe:

**Use a dedicated integration key, not your owner credentials.** Ghost Admin → Settings → Integrations → Add custom integration → copy the Admin API Key. This key is isolated to the integration, fully revocable, and scoped to post/image/member operations — your owner account is never exposed.

**The credentials file is read-only at runtime.** The skill reads `~/.openclaw/credentials/ghost-admin.json` to generate a short-lived JWT (5-minute expiry). Nothing is written back to the file. Tokens are captured to shell variables, never logged or persisted.

**Network calls.** Core publishing calls go only to your Ghost domain. One optional exception: when you embed a YouTube video, the skill fetches public embed data from YouTube's oEmbed endpoint (no credentials sent). Analytics tools (Plausible, Fathom, GA4) and Google Search Console are used only if you set them up yourself with your own keys. No telemetry.

**Revocation is instant.** If you need to cut access, delete the integration in Ghost Admin → Settings → Integrations. All tokens derived from that key immediately stop working.

Keep the credentials file out of shared folders and version control. Restrict access to your user account only using your OS file permission settings.

### Ghost Platform Limitations (Out of Scope)

These operations return `403` for integration tokens — they are Ghost platform restrictions, not skill gaps. This skill does not cover them and does not provide browser workarounds:

- **Staff management** — owner-only, no API path
- **Site settings / code injection** — `403 NoPermissionError` by design
- **Redirects and routes files** — `POST /ghost/api/admin/redirects/` returns `403` with integration tokens

Theme management (upload + activation) is fully supported via the Admin API — see Workflow 15 below.

If you hit a `NoPermissionError` on settings write endpoints, that is expected Ghost behavior — not a bug in this skill.

### Credentials Setup

Create a credentials file at `~/.openclaw/credentials/ghost-admin.json`:

```json
{
  "url": "https://your-site.ghost.io",
  "key": "id:secret"
}
```

Stored at: `~/.openclaw/credentials/ghost-admin.json` (fields: `url`, `key`)

Get your key: Ghost Admin > Settings > Integrations > Add custom integration > Admin API Key.

You create and own this file. The skill only reads it; it never writes or changes it, and it sets up no background job, startup script or stored state. Restrict it to your user (for example `chmod 600`). The key is sent only to the Ghost URL in the same file, in the Authorization header of Admin API calls. Local notes files such as `memory/publishing.md` (Workflow 9) are optional and only used if you ask for them.

Covers: all post operations, image uploads, scheduling, newsletters, analytics, batch updates.

### Authentication

Ghost uses short-lived JWT tokens. Generate one before every API call — they expire in 5 minutes.

**Pure Node.js — no npm required.**

Token generation uses Node.js built-ins (`fs` and the standard HMAC module) and the Admin API key format (`id:secret`). The full implementation is in `references/api.md` under Authentication — copy the token generation script into your workflow, capture the output to a shell variable, and pass it as `Authorization: Ghost {token}` on all requests.

Tokens expire in 5 minutes. Regenerate before each API call or every 50 posts in batch operations.

### Core Operations

**Publish a post + send as newsletter (one call)**

```bash
# Only after the newsletter_send_confirmation gate: the user said yes to this specific send.
curl -s -X POST "{url}/ghost/api/admin/posts/?source=html&newsletter={newsletter_slug}&email_segment=all" \
  -H "Authorization: Ghost {token}" \
  -H "Content-Type: application/json" \
  -d '{"posts":[{
    "title": "Your Title",
    "html": "<p>Your content</p>",
    "status": "published"
  }]}'
```

This is the killer feature — one API call publishes to the web and sends to all subscribers simultaneously. Do not publish first and try to send separately. Both `newsletter` and `email_segment` go on the query string, never in the JSON body. To publish without emailing anyone, drop the query string. If you miss the `email_segment` field on first publish, the newsletter cannot be resent via API — it is a one-shot operation.

**Create a draft**

Same as above with `"status": "draft"`. No email sent.

**Update an existing post**

```bash
# 1. Fetch post to get updated_at (required)
curl -s "{url}/ghost/api/admin/posts/{id}/" -H "Authorization: Ghost {token}"

# 2. Update with updated_at included
curl -s -X PUT "{url}/ghost/api/admin/posts/{id}/?source=html" \
  -H "Authorization: Ghost {token}" \
  -H "Content-Type: application/json" \
  -d '{"posts":[{"html":"<p>New content</p>","updated_at":"{fetched_updated_at}"}]}'
```

**List posts**

```bash
curl -s "{url}/ghost/api/admin/posts/?limit=15&filter=status:draft&fields=id,title,slug,status,updated_at" \
  -H "Authorization: Ghost {token}"
```

**Upload image**

```bash
curl -s -X POST "{url}/ghost/api/admin/images/upload/" \
  -H "Authorization: Ghost {token}" \
  -F "file=@/path/to/image.jpg" \
  -F "purpose=image"
# Returns URL — use as feature_image value
```

**Schedule a post**

Add `"status": "scheduled"` and `"published_at": "2026-03-20T18:00:00.000Z"` (UTC).

### HTML Content

Always use `?source=html` in the request URL. Ghost accepts raw HTML in the `html` field.

**Standard article:** `<p>`, `<h2>`, `<h3>`, `<hr>`, `<blockquote>`, `<ul>`, `<ol>`

**Book-style literary typography** — ideal for fiction, essays, and long-form literary content:

```html
<div style="font-family: Georgia, serif; text-align: justify; hyphens: auto; -webkit-hyphens: auto;" lang="en">
  <p style="text-indent: 2em; margin-bottom: 0; margin-top: 0;">Paragraph one.</p>
  <p style="text-indent: 2em; margin-bottom: 0; margin-top: 0;">Paragraph two — no gap, indent only.</p>
</div>
```

**YouTube embed (native card only, see gate `youtube_native_embed`):**

Never send a raw iframe, even inside `kg-embed-card` markup. Insert a Lexical `embed` node:

```json
{"type":"embed","version":1,"url":"https://www.youtube.com/watch?v={VIDEO_ID}","embedType":"video",
 "html":"<oEmbed html>","metadata":{"...":"oEmbed JSON"},"caption":""}
```

Get `html` and `metadata` from `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={VIDEO_ID}&format=json`. If you built the post from HTML (`?source=html`), fetch its `lexical` afterwards and swap any `html` node holding an iframe for this embed node (PUT with current `updated_at`).

**Email rules — critical:**

- JS is stripped in email delivery. No scripts or interactive elements.
- Subscribe widgets are web-only — stripped from email.
- Ghost wraps content in its own email template. Don't add headers or footers.
- Videos: native embed card only. Raw iframes leave a blank gap and no video link in email.
- Layout: no flexbox in HTML cards (email drops it). Use a `<table>` for side-by-side image and text.
- The `email_segment` field only fires on first publish. It must be in the same API call as `"status": "published"`.

### Migration Workflows

See `references/workflows-publishing.md` (Workflow 2) for the Squarespace playbook and `references/workflows.md` for the index of the other playbooks:

- Squarespace XML export > Ghost batch import (proven — full blog migrated in one afternoon)
- WordPress XML migration
- Substack CSV + HTML migration
- Batch feature image updates
- DOCX > book-style Ghost posts with YouTube embeds
- Native audio card embedding (upload MP3, embed as Ghost audio card)
- Theme management (JWT upload via Admin API)
- **Site audit** — scan all published posts for missing feature images, excerpts, meta descriptions, tags, stale slugs, and untouched content (Workflow 14)
- **Content performance intelligence** — three-section report: email performance (open rate, click rate, CTO, divergence analysis), web-only post health + amplification candidates, pages health snapshot. Audience snapshot with subscriber tier breakdown. (Workflow 15)
- **Batch excerpt push** — write custom excerpts to all posts in a single run. 300-char hard cap, slug-based targeting, skip/fail reporting. Proven on 65 posts in production. (Workflow 16)
- **GSC → Ghost indexing & SEO repair loop** — triage GSC coverage report, classify unindexed URLs, submit real posts for indexing, accelerate discovery with internal links. Note: redirect rule writes are blocked by Ghost's API for integration tokens — redirect management is outside this skill's scope. (Workflow 17)
- **Send a newsletter for an already-published post** — revert to draft, republish with the newsletter on the query string and the original `published_at`, verify the email record. No browser, no staff session. (Workflow 18)

See `references/api.md` for complete endpoint documentation, error codes, and token generation details.

### Common Pitfalls

- `409 on PUT` — must include `updated_at` from a fresh fetch
- Email not sending — `email_segment` only fires on first publish; use Ghost admin to resend
- Rate limiting — add 500ms delay between calls in batch scripts
- Token expired mid-batch — regenerate every 50 posts in long operations
- `tags` in `fields` param causes `400 BadRequestError` — use `&include=tags` instead
- External script tag in code injection pointing to a local/LAN hostname will silently fail on the live HTTPS site — mixed content + Private Network Access policy blocks it. All search/widget JS must be inline in the code injection block.
- `PUT /admin/settings/` always returns `403` with integration tokens — site settings are outside this skill's scope
- `GET /admin/integrations/` also returns `403` — copy the Content API key yourself from Ghost Admin > Settings > Integrations
- **Custom theme: `{{content}}` must be triple-braced** — in any custom `.hbs` template, always use `{{{content}}}` (three braces). Double-braced `{{content}}` escapes the HTML and renders `undefined` instead of the post body.
- **Custom excerpts drive search** — Ghost's Content API `fields=excerpt` returns the custom excerpt, not body text. If a post needs to surface in client-side search for a keyword, that keyword must appear in the custom excerpt.
- **Links inside HTML cards in Lexical are double-escaped** — regex on `"url":"..."` fields won't find them. Use `json.dumps(lexical)` → string replace → `json.loads()` to safely find and replace any URL pattern inside embedded HTML.
- **Ghost's sitemap is always clean** — Ghost Pro auto-generates sitemaps using the configured site URL. No manual sitemap editing needed.
- **Squarespace migration leaves /blog/ links** — batch imports preserve old internal link paths with the `/blog/` prefix. After any Squarespace import, audit all posts for `/blog/` references and fix them via the API.
- **`POST /admin/redirects/upload/` returns `403`** — redirect management is blocked for integration tokens by Ghost's platform design. Outside the scope of this skill.


### Tag Management

Ghost's Admin API supports full tag CRUD. Tag writes (create, update, delete, bulk assign) run only when the user explicitly asks; deletes also pass the `delete_confirmation` gate. These endpoints require an **Admin-level token** (owner or staff with Admin role). Integration tokens return `403` — if that happens, see the safe-mode note below.

**List all tags**

```python
r = requests.get(
    f'{GHOST_URL}/ghost/api/admin/tags/?limit=all',
    headers=headers
)
tags = r.json().get('tags', [])
for tag in tags:
    print(tag['id'], tag['name'], tag['slug'])
```

**Create a tag**

```python
r = requests.post(
    f'{GHOST_URL}/ghost/api/admin/tags/',
    headers=headers,
    json={"tags": [{"name": "Your Tag", "slug": "your-tag"}]}
)
if r.status_code == 403:
    print("Safe-mode: Admin token requires owner-level permissions for tag endpoints. Add tags manually in Ghost Admin or use an owner token.")
else:
    tag = r.json()['tags'][0]
    print(tag['id'], tag['name'])
```

**Update a tag**

```python
# Fetch tag id first via list, then:
r = requests.put(
    f'{GHOST_URL}/ghost/api/admin/tags/{TAG_ID}/',
    headers=headers,
    json={"tags": [{"id": TAG_ID, "name": "Updated Name", "slug": "updated-slug"}]}
)
if r.status_code == 403:
    print("Safe-mode: owner-level token required for tag updates.")
```

**Delete a tag**

Only after the `delete_confirmation` gate: show the user the tag ID and name, and wait for an explicit yes. Deleting a tag removes it from every post that carries it.

```python
r = requests.delete(
    f'{GHOST_URL}/ghost/api/admin/tags/{TAG_ID}/',
    headers=headers
)
if r.status_code == 403:
    print("Safe-mode: owner-level token required for tag deletion.")
elif r.status_code == 204:
    print("Tag deleted.")
```

**Bulk assign a tag to multiple posts**

```python
# Fetch posts, then PATCH each with the tag added
posts = requests.get(
    f'{GHOST_URL}/ghost/api/admin/posts/?limit=all&include=tags',
    headers=headers
).json()['posts']

for post in posts:
    existing_tags = [{"id": t["id"]} for t in post.get("tags", [])]
    if not any(t["id"] == TAG_ID for t in existing_tags):
        existing_tags.append({"id": TAG_ID})
        requests.put(
            f'{GHOST_URL}/ghost/api/admin/posts/{post["id"]}/',
            headers=headers,
            json={"posts": [{"id": post["id"], "updated_at": post["updated_at"], "tags": existing_tags}]}
        )
        print(f"Tagged: {post['title']}")
```

> **Safe-mode note:** All tag write endpoints (`POST`, `PUT`, `DELETE`) require owner-level Admin API credentials. If you get a `403`, either switch to an owner token or manage tags manually in Ghost Admin → Settings → Tags. The list endpoint (`GET`) works with standard integration tokens.

### Changelog
- **2.6.3** (2026-12-14): Review fixes. Publish-and-send example now puts the newsletter and email_segment on the URL query string after explicit confirmation. Workflow 6 creates a draft first and publishes in a separate step. Added a confirmation note before tag deletion. Added a privacy warning for third-party analytics. Content API read documented as public and read-only, with the key copied by the owner from Ghost Admin. Removed a command that piped a response into an interpreter. Split the large workflows reference into four files so each can be read in full. Clarified that the credentials file is user-created and the skill sets up no persistence.
- **2.6.2** (2026-12-13): Security review fixes. Added hard gates `newsletter_send_confirmation`, `delete_confirmation`, `automation_opt_in`. Removed the browser code-injection pattern and the Content-key-from-HTML tip. Network disclosure now lists optional YouTube oEmbed and user-configured analytics. Declared requirements in standard metadata.
- **2.6.1** (2026-10-15): Added hard gate `youtube_native_embed`. Video embeds must be native Lexical embed cards; raw iframes (the old documented pattern) left a blank gap and no video link in newsletters. Replaced all iframe examples. Added no-flexbox-in-email rule.
- **2.6.0** (2026-10-13; ClawHub numbering — previous ClawHub release was 2.5.3): Newsletter fixes from production. Added Workflow 18 (send a newsletter for an already-published post via revert-and-republish; no staff session needed). Corrected the `publish_email_atomic` gate, which wrongly said a post-publish send was impossible via API. Moved `newsletter`/`email_segment` to query-string params in all examples. Documented the 403 on `/emails/` for integration keys and why recipient counts run below subscriber counts.

### License

MIT-0. Copyright (c) 2026 @highnoonoffice.

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

More from High Noon Office: [Crew Handoff](https://clawhub.ai/highnoonoffice/skills/crew-handoff), a free, structured handoff format for running a crew of AI agents.

More from this publisher: Multi-Agent App Design (https://www.josephvoelbel.com/multi-agent-app-design/)
