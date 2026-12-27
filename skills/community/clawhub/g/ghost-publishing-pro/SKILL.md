---
name: ghost-publishing-pro
version: 2.7.2
description: "Headless Ghost publishing. Write, audit, and automate your entire Ghost operation from your AI workflow — 18 workflows covering article publishing, newsletter sends (including already-published posts), batch imports, site health audits, email performance, bulk excerpt push, and GSC indexing repair. All writes and authenticated reads use the Ghost Admin API only; the reference also documents public, read-only Content API calls for client-side search. No browser automation. Uses only a dedicated Custom Integration Admin API key, never owner or staff credentials. Deletes (posts, pages, and tags) and newsletter sends require explicit user confirmation. Optional webhook workflows that would share subscriber data with third-party services such as Zapier or Slack are opt-in, disclose the personal data involved, and need the user's explicit confirmation first."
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

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the Ghost Publishing Pro skill (ClawHub: highnoonoffice/skills/ghost-publishing-pro).

1. Find the skill. If it is installed, open its folder (usually skills/ghost-publishing-pro/ or ~/.openclaw/skills/ghost-publishing-pro/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/ghost-publishing-pro so I can install it.
2. Read SKILL.md first, including "Safety Rules (always apply)". Open references/execution-gates.md for the full gates, and open only the references/ files the task needs: references/api.md for endpoints and token generation, references/workflows.md for the index of the 18 workflows, and the one workflow file it points to.
3. Walk me through setup and the task one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check things read-only first: whether ~/.openclaw/credentials/ghost-admin.json exists (never print the key), and the current state of any post, tag, or file you would touch.
5. Before any write, overwrite, publish, newsletter send, schedule, bulk change, routes or redirects upload, or delete (including deleting a tag), show me exactly what will change and wait for my explicit yes. A yes for one action is not a yes for the next.
6. When you finish, give me a short receipt: what changed, where (post title or ID, file, URL), and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop for every request, from first setup to a single post edit.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Publish this draft as a post, without emailing anyone."
   - "Update the text or SEO fields on an existing post."
   - "Run a site health audit and tell me what to fix."
2. **Inspect the existing setup, read-only.** Check that Node.js and curl are installed and that `~/.openclaw/credentials/ghost-admin.json` exists with `url` and `key` (never print the key). Fetch the current post, tag, or file before proposing any change. If credentials are missing, walk through **Credentials Setup** below.
3. **Propose a short plan in plain language.** Say what you will read, what you will create or change, and whether anything goes live or reaches subscribers.
4. **Confirm before any write, overwrite, publish, send, or delete.** Show the exact target (post title and ID, tag name and ID, file name) and what changes, then wait for an explicit yes. Deletes (posts, pages, and tags), newsletter sends, bulk operations, automations, and routes or redirects uploads each need their own yes.
5. **Execute and report a receipt.** Say what changed, where, and the next step, for example "Updated 'Spring Letter' (ID 64ab…), status still draft. Want me to schedule it?"

## Safety Rules (always apply)

Full gates, unchanged: [`references/execution-gates.md`](references/execution-gates.md). Summary of every gate:

- **`credentials_check`** — Before any Ghost API call, confirm `~/.openclaw/credentials/ghost-admin.json` exists with both `url` and `key`. If not, stop and run Credentials Setup.
- **`fetch_before_put`** — Before any PUT on a post, fetch it this session and include its current `updated_at`. A PUT without it returns 409.
- **`publish_email_atomic`** — To publish and email in one call, put `?newsletter={slug}&email_segment={segment}` on the query string of the call that sets `"status": "published"`, and only with the user's approval. Email fires only on the draft → published transition. For an already-published post that was never emailed, use Workflow 18.
- **`youtube_native_embed`** — Video embeds must be native Lexical `embed` cards, never raw iframes (iframes leave a blank gap and no link in email).
- **`newsletter_send_confirmation`** — Before any newsletter send, tell the user the post title, newsletter, segment, and approximate recipient count, and wait for an explicit yes for that specific send. A send cannot be recalled.
- **`delete_confirmation`** — Before deleting any post, page, **or tag**, show the exact ID and title (or tag name), say what else the deletion affects (deleting a tag removes it from every post that carries it), offer the reversible alternative where one exists, and wait for an explicit yes. Deletion cannot be undone. This applies everywhere a delete appears, including Tag Management below and `DELETE /posts/{id}/` in `references/api.md`.
- **`automation_opt_in`** — Create cron jobs, scheduled tasks, or webhooks (Workflows 9 and 11) only when the user explicitly asks and approves the schedule, target, and action.
- **`bulk_write_approval`** — Before any bulk operation (batch update, batch tag, batch excerpt, migration import), state the scope and post count and wait for explicit approval.
- **`settings_wall`** — Site settings, code injection, redirects, and staff return 403 for integration tokens. Do not attempt them and do not suggest browser fallback. Routes and redirects files are changed only by the site owner, by hand in Ghost Admin, after backing up and merging as described in the workflow files.
- **`image_upload_method`** — curl multipart (`-F file=@... -F purpose=image`) to `/images/upload/` works correctly on current tooling (verified: macOS, curl 8.7.1, zsh — HTTP 201, clean response). The prior claim that curl "silently fails on macOS zsh" for this endpoint was wrong and is retracted; use curl or Python requests for image upload, whichever fits the rest of the workflow. If a real failure is hit on a specific OS/curl version, log the exact version and error before treating it as a platform limitation again.
- **Routes and redirects files** — A Ghost Labs upload replaces the whole file. Always download and back up the existing file first, merge changes into it so existing routes and redirects are preserved, warn that the file controls live URLs, show the diff, and upload only after the user's explicit yes.

---

### Before You Install

This skill has three hard requirements:

- **Node.js** installed locally (`node --version` to verify)
- **curl** installed (`curl --version` to verify — standard on macOS/Linux)
- **Ghost Admin API key** stored at `~/.openclaw/credentials/ghost-admin.json`

If those three aren't ready, start with the **Credentials Setup** section below. Everything else in this skill assumes they're in place.

---

### Start Here

New here? Start with the **Library Prompt** at the top of this file.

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

Get your key: Ghost Admin > Settings > Integrations > Add custom integration > Admin API Key. Use only this dedicated Custom Integration key. Never put owner credentials, a personal staff session token, or any broader credential in this file.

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
<div style="font-family: Georgia, serif; text-align: justify; hyphens: auto; -webkit-hyphens: auto;" lang="{LANG}">
  <p style="text-indent: 2em; margin-bottom: 0; margin-top: 0;">Paragraph one.</p>
  <p style="text-indent: 2em; margin-bottom: 0; margin-top: 0;">Paragraph two — no gap, indent only.</p>
</div>
```

Set `{LANG}` to the language the content is actually written in (for example `en` or `es`); ask the user if unsure.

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

Ghost's Admin API supports full tag CRUD. Tag writes (create, update, delete, bulk assign) run only when the user explicitly asks and confirms. Creating, renaming, or bulk-assigning a tag needs a yes for that change; **deleting a tag always requires the user's explicit confirmation first** (gate `delete_confirmation`), with no exceptions. Use only the dedicated Custom Integration Admin API key from `ghost-admin.json` for tag operations. Never switch to owner credentials, a personal staff token, or any broader credential. If the integration key gets a `403` on a tag write, stop and let the site owner make that tag change by hand in Ghost Admin → Settings → Tags (see the safe-mode note below).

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
# Run only after the user has explicitly confirmed creating this specific tag.
r = requests.post(
    f'{GHOST_URL}/ghost/api/admin/tags/',
    headers=headers,
    json={"tags": [{"name": "Your Tag", "slug": "your-tag"}]}
)
if r.status_code == 403:
    print("Safe-mode: the integration key cannot create tags (403). Do not switch credentials; ask the site owner to add the tag manually in Ghost Admin > Settings > Tags.")
else:
    tag = r.json()['tags'][0]
    print(tag['id'], tag['name'])
```

**Update a tag**

```python
# Fetch tag id first via list, then:
# Run only after the user has explicitly confirmed this specific tag change.
r = requests.put(
    f'{GHOST_URL}/ghost/api/admin/tags/{TAG_ID}/',
    headers=headers,
    json={"tags": [{"id": TAG_ID, "name": "Updated Name", "slug": "updated-slug"}]}
)
if r.status_code == 403:
    print("Safe-mode: the integration key cannot update tags (403). Do not switch credentials; ask the site owner to update the tag manually in Ghost Admin > Settings > Tags.")
```

**Delete a tag**

**Requires explicit user confirmation.** Before running the delete below: show the user the tag ID and name, tell them deleting a tag removes it from every post that carries it and cannot be undone, and wait for an explicit yes for this specific tag. Never delete a tag as part of a cleanup or batch unless the user confirmed each tag.

```python
# STOP: do not run this request until the user has explicitly said yes to deleting this specific tag
# (show the tag ID and name and what the deletion affects first, as described above).
if not user_confirmed_this_tag_deletion:  # set True only by the user's explicit yes for this tag
    raise SystemExit("Tag deletion skipped: explicit user confirmation is required.")

r = requests.delete(
    f'{GHOST_URL}/ghost/api/admin/tags/{TAG_ID}/',
    headers=headers
)
if r.status_code == 403:
    print("Safe-mode: the integration key cannot delete tags (403). Do not switch credentials; ask the site owner to delete the tag manually in Ghost Admin > Settings > Tags.")
elif r.status_code == 204:
    print("Tag deleted.")
```

**Bulk assign a tag to multiple posts**

This is a bulk write (gate `bulk_write_approval`): show how many posts will change and wait for explicit approval first. Each post is updated with its current `updated_at`.

```python
# Fetch posts, then PATCH each with the tag added
# Run only after the user has explicitly approved this bulk change (post count and tag shown).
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

> **Safe-mode note:** Tag write endpoints (`POST`, `PUT`, `DELETE`) may return `403` for a Custom Integration Admin API key, depending on the Ghost version and the operation. If that happens, stop. Do **not** switch to owner credentials, a staff token, or any broader credential. Tell the user, and let the site owner make the tag change by hand in Ghost Admin → Settings → Tags. The list endpoint (`GET`) works with standard integration tokens.

### Changelog
- **2.7.1** (2026-12-22): Green-badge fixes. Tag Management now uses only the dedicated Custom Integration Admin API key: removed the advice to switch to an owner token after a `403`, and a `403` now stops and sends the site owner to Ghost Admin instead. Tag create, update, bulk assign, and delete examples now state the confirmation requirement in the code itself, and the delete example stops unless the user confirmed that specific tag. Workflow 11 Zapier/Slack subscriber notification now discloses that member email addresses go to Zapier and Slack, defaults to counts or redacted identifiers, and requires the user's explicit confirmation before setup; subscriber emails are never forwarded automatically. Book-style formatting sets `lang` to the content's actual language instead of always English. Frontmatter description now states the credential scope, the tag-deletion confirmation, and the opt-in subscriber-data rule.
- **2.7.0** (2026-12-22): Library Prompt redesign. Added a copy-paste Library Prompt and a 5-step walkthrough at the top of SKILL.md. Moved the XML execution gates unchanged to `references/execution-gates.md` and kept a plain-language summary of every gate in SKILL.md. Review fixes: Workflow 17 now requires downloading and backing up the existing `routes.yaml`, merging changes so existing routes are preserved, warning that the file controls live URLs, and the owner's explicit yes before upload; tag deletion and bulk tag assignment now state the confirmation requirement explicitly; `DELETE /posts/{id}/` in `references/api.md` keeps its confirmation rule and notes the same for pages.
- **2.6.3** (2026-12-14): Review fixes. Publish-and-send example now puts the newsletter and email_segment on the URL query string after explicit confirmation. Workflow 6 creates a draft first and publishes in a separate step. Added a confirmation note before tag deletion. Added a privacy warning for third-party analytics. Content API read documented as public and read-only, with the key copied by the owner from Ghost Admin. Removed a command that piped a response into an interpreter. Split the large workflows reference into four files so each can be read in full. Clarified that the credentials file is user-created and the skill sets up no persistence.
- **2.6.2** (2026-12-13): Security review fixes. Added hard gates `newsletter_send_confirmation`, `delete_confirmation`, `automation_opt_in`. Removed the browser code-injection pattern and the Content-key-from-HTML tip. Network disclosure now lists optional YouTube oEmbed and user-configured analytics. Declared requirements in standard metadata.
- **2.6.1** (2026-10-15): Added hard gate `youtube_native_embed`. Video embeds must be native Lexical embed cards; raw iframes (the old documented pattern) left a blank gap and no video link in newsletters. Replaced all iframe examples. Added no-flexbox-in-email rule.
- **2.6.0** (2026-10-13; ClawHub numbering — previous ClawHub release was 2.5.3): Newsletter fixes from production. Added Workflow 18 (send a newsletter for an already-published post via revert-and-republish; no staff session needed). Corrected the `publish_email_atomic` gate, which wrongly said a post-publish send was impossible via API. Moved `newsletter`/`email_segment` to query-string params in all examples. Documented the 403 on `/emails/` for integration keys and why recipient counts run below subscriber counts.

### License

MIT-0. Copyright (c) 2026 @highnoonoffice.

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

More from High Noon Office: [Crew Handoff](https://clawhub.ai/highnoonoffice/skills/crew-handoff), a free, structured handoff format for running a crew of AI agents.

More from this publisher: Ghost Publishing Pro Kit, $9 Early Access, regularly $29 (https://buy.polar.sh/polar_cl_RvMrlvTuCGSM2ldaetVIlmMt5hs0FK22kyaOZ1f7uVa). All High Noon Office kits and skills: https://www.josephvoelbel.com/products/
