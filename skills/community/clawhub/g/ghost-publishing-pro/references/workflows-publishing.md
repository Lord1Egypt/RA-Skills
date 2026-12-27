# Ghost Publishing Workflows, part 1 of 4: publish, migrate, batch update, images, imports, video posts

Proven workflows from real production use on a Ghost Pro site.

---

## Credentials Setup

**Credentials file:** `~/.openclaw/credentials/ghost-admin.json`
```json
{
  "url": "https://your-site.ghost.io",
  "key": "id:secret"
}
```

**Get your key:** Ghost Admin > Settings > Integrations > Add custom integration > Admin API Key.

This single integration token covers the full publishing workflow: post creation, updates, image uploads, newsletter sends, batch operations, analytics reads.

---

## Workflow 1: Write and Publish a New Article

1. Generate JWT token (see api.md)
2. POST to `/posts/?source=html` with:
   - `status: "draft"` to start
   - Full HTML content (see HTML Content Guidelines below)
   - Tags, excerpt, feature_image if ready
3. Review in Ghost admin browser if needed
4. Update post: `PUT /posts/{id}/?newsletter={newsletter_slug}&email_segment=all` with `status: "published"` and the current `updated_at` to publish + send newsletter simultaneously

**Critical:** Ghost publish + newsletter send is ONE action, and `newsletter`/`email_segment` go on the query string, not in the body. If a post was already published without the email, use Workflow 18.

---

## Workflow 2: Migrate from Squarespace (Proven — full blog migrated in one afternoon)

**What you'll need:**
- Squarespace XML export (Settings → Advanced → Import/Export)
- Node.js script to parse and batch import

**The migration script pattern (Node.js):**

This workflow requires one third-party npm package. Install it before running:

```bash
npm install fast-xml-parser@5.7.2
```

```js
const { XMLParser } = require('fast-xml-parser');
// Parse items from channel.item array
// For each post: clean HTML, generate slug, set published_at from pubDate
// POST to Ghost API with 500ms delay between calls
```

**Key cleanup steps:**
1. Strip Squarespace wrapper divs and widget markup
2. Convert Squarespace image URLs → either re-upload to Ghost or keep external
3. Clean slugs (remove date prefixes like `/2015/10/25/`, normalize to hyphen-case)
4. Set `published_at` from original post date to preserve chronology
5. Map categories → Ghost tags

**WordPress migration:** Same pattern, different XML schema. WordPress uses `<wp:post_name>` for slugs, `<content:encoded>` for HTML body.

**Substack migration:** Export CSV + HTML files from Substack dashboard. Parse CSV for metadata, read HTML files for content. Same batch POST pattern.

---

## Workflow 3: Batch Update Existing Posts

Use case: Update feature images, fix formatting across many posts, add tags, change slugs.

```js
// 1. Fetch all posts with pagination
GET /posts/?limit=15&page=1&fields=id,title,slug,status,updated_at,feature_image

// 2. Loop through pages until meta.pagination.next is null

// 3. For each post that needs updating:
PUT /posts/{id}/ with updated_at from fetched post
// 500ms delay between calls
```

**Always include `updated_at`** from the fetched post — Ghost uses optimistic locking and will 409 without it.

---

## Workflow 4: Upload Image and Set as Feature Image

```bash
# 1. Upload image
curl -X POST "{url}/ghost/api/admin/images/upload/" \
  -H "Authorization: Ghost {token}" \
  -F "file=@/path/to/image.jpg" \
  -F "purpose=image"
# Returns image URL
# Upload only the image file the user named. Do not upload files from other locations.

# 2. Set on post
curl -X PUT "{url}/ghost/api/admin/posts/{id}/?source=html" \
  -H "Authorization: Ghost {token}" \
  -H "Content-Type: application/json" \
  -d '{"posts":[{"feature_image":"https://returned-url","updated_at":"..."}]}'
```

---

## HTML Content Guidelines

Ghost accepts raw HTML via `?source=html`. Inject a full HTML string as the `html` field.

**Standard structure:**
```html
<p>Opening paragraph.</p>

<h2>Section heading</h2>

<p>Body paragraph.</p>

<hr>

<p>Closing paragraph.</p>
```

**Book-style typography** (for literary/fiction content):
```html
<div style="font-family: Georgia, serif; text-align: justify; hyphens: auto; -webkit-hyphens: auto; lang='{LANG}'">
  <p style="text-indent: 2em; margin-bottom: 0; margin-top: 0;">First paragraph of story.</p>
  <p style="text-indent: 2em; margin-bottom: 0; margin-top: 0;">Second paragraph — no gap between paragraphs, indent only.</p>
</div>
```

Key book-style rules:
- `text-align: justify` + `hyphens: auto` — justified text with hyphenation
- `text-indent: 2em` on paragraphs — indent instead of gap
- `margin-bottom: 0; margin-top: 0` — no paragraph spacing
- Set `lang` to the language the content is actually written in (for example `lang="en"` for English, `lang="es"` for Spanish). If unsure, ask the user which language to use
- `font-family: Georgia, serif` for book feel

**YouTube embed:** native Lexical `embed` card only. See SKILL.md gate `youtube_native_embed`. Never a raw iframe.

**Email newsletter rules (critical):**
- JS is stripped in Ghost email delivery — no interactive elements
- Subscribe widgets are web-only — stripped from email
- Ghost wraps articles in its own email template — don't add email headers/footers in HTML
- Keep email-safe: no `<script>`, no `position: fixed`, no complex CSS
- Ghost email send is one-shot — publish + `email_segment` in the same API call

**Footer template (standard newsletter CTA):**
```html
<hr>
<p><em>If you're reading this on the web, you can get articles straight to your inbox — 
no spam, unsubscribe anytime.</em></p>
```

---

## Workflow 5: DOCX Fiction/Essay Collection Batch Import

Use case: Import a collection of stories or essays from a DOCX as individual Ghost posts with book-style formatting.

**Source:** DOCX converted to HTML, then parsed piece by piece.

**Story detection:** Each piece starts with an `<h2>` tag (title). Split the full HTML on `<h2>` boundaries.

**Per-post structure:**
```html
<!-- Inline title -->
<h1 style="font-family: Georgia, serif; text-align: center;">{TITLE}</h1>
<h3 style="text-align: center; color: #666;">{AUTHOR NAME}</h3>
<hr>

<!-- Book-style body -->
<div style="font-family: Georgia, serif; text-align: justify; hyphens: auto; -webkit-hyphens: auto;" lang="{LANG}">
  {PARAGRAPHS with text-indent styling}
</div>

<!-- YouTube embed if applicable -->
{EMBED}

<!-- Footer -->
<hr>
<p><em>Footer text here.</em></p>
```

**Tags:** Match your collection name and content type (e.g., `["Fiction", "Short Stories"]`)

**Slug pattern:** `story-title` or `story-title-author-name`

**Status:** `draft` initially — review before publishing.

---

## Common Pitfalls

- **409 on PUT** — Always re-fetch post to get current `updated_at` before updating
- **Email not sending** — `newsletter` and `email_segment` must be query-string params on the publishing call (the verified route), and the send fires only on draft → published. Already published and never emailed? Use Workflow 18.
- **403 on /emails/** — that endpoint is staff-session only. Integration keys cannot create emails directly. Use the publish transition instead.
- **HTML rendering wrong** — Always use `?source=html` parameter on POST/PUT
- **Token expired mid-batch** — Regenerate token every 50 posts in long batch operations
- **Rate limiting** — Add 500ms delay between API calls in batch scripts; Ghost will 429 without it
- **Image upload fails** — Check file size (under 10MB), format (JPG/PNG/GIF/WebP), and that purpose field is set

---

## Workflow 6: YouTube Video Post (Thumbnail + Embed)

Use case: Publish a post built around a YouTube video — custom thumbnail as feature image, embedded player, structured content around it.

**Step 1: Upload your custom thumbnail as the feature image**
```bash
curl -s -X POST "{url}/ghost/api/admin/images/upload/" \
  -H "Authorization: Ghost {token}" \
  -F "file=@/path/to/thumbnail-1280x720.jpg" \
  -F "purpose=image"
# Copy the returned URL
```

**Step 2: Create the post with feature image as a draft**, then **Step 3: insert the video as a native embed card** (fetch `lexical`, insert the embed node from SKILL.md after the intro paragraph, PUT with current `updated_at`). **Step 4: publish** as a separate call with the latest `updated_at`, so the email includes the card. Add `?newsletter={newsletter_slug}&email_segment=all` to the Step 4 publish call only if the user approved that send (gates `publish_email_atomic` and `newsletter_send_confirmation`); leave it off for web-only. Step 2 call: `POST /posts/?source=html`
```json
{
  "posts": [{
    "title": "Video Title",
    "html": "<p>Intro paragraph setting up the video.</p>\n\n<p>Description or transcript excerpt below the video.</p>",
    "feature_image": "https://your-ghost-site.com/content/images/returned-thumbnail-url.jpg",
    "status": "draft",
    "tags": [{"name": "Video"}]
  }]
}
```

**YouTube embed rules:**
- Native Lexical `embed` node only. A raw iframe (even with `kg-embed-card` classes) breaks in email: blank 16:9 gap, no link to the video
- Use the watch URL (`youtube.com/watch?v=`) as `url`; Ghost builds the responsive player
- Thumbnail dimensions: 1280×720 (16:9) — Ghost crops to this for feature image display
- In email, the native card renders as a thumbnail with a play button linking to YouTube
