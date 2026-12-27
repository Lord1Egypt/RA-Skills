# Ghost Publishing Workflows, part 2 of 4: formatting, newsletter strategy, agent patterns, analytics, webhooks, SEO, multi-site

Credentials, gates and shared rules are in SKILL.md and references/workflows-publishing.md.

---

## Workflow 7: Content Formatting Recipes

Copy-paste HTML patterns for common Ghost content needs.

**Pull quote:**
```html
<blockquote style="border-left: 4px solid #c8a84b; padding-left: 1em; font-style: italic; color: #555;">
  The sentence you want to emphasize.
</blockquote>
```

**Callout box:**
```html
<div style="background: #f9f5e7; border: 1px solid #e8d5a3; border-radius: 4px; padding: 1em 1.25em; margin: 1.5em 0;">
  <strong>Note:</strong> Your callout text here.
</div>
```

**Section separator (thematic break):**
```html
<hr style="border: none; border-top: 1px solid #e0e0e0; margin: 2em 0;">
```

**Image with caption:**
```html
<figure>
  <img src="https://image-url.jpg" alt="Description">
  <figcaption style="text-align: center; font-size: 0.85em; color: #888; margin-top: 0.5em;">Caption text here.</figcaption>
</figure>
```

**Footnote-style aside:**
```html
<p style="font-size: 0.85em; color: #777; border-top: 1px solid #eee; padding-top: 0.75em; margin-top: 2em;">
  ¹ Footnote or clarification text here.
</p>
```

**Two-column layout (web-only — stripped in email):**
```html
<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5em;">
  <div><p>Left column content.</p></div>
  <div><p>Right column content.</p></div>
</div>
```

---

## Workflow 8: Newsletter Strategy Patterns

Hard-won Ghost email lessons from production use.

**The one-shot rule:**
Email only fires on a draft → published transition, and only when `newsletter` and `email_segment` are on that call's **query string**. Adding them to an already-published post does nothing. The best path is to include them on the first publish. If you missed it and the post has never been emailed, Workflow 18 recovers it via the API. Ghost will email a given post only once.

**Email-safe content:**
Ghost sends HTML email through its own template wrapper. What gets stripped:
- All `<script>` tags
- `position: fixed` and `position: sticky`
- Subscribe portal widgets (`##subscribe##`)
- Custom fonts loaded via `@font-face`
- External CSS files

What works in email:
- Inline styles
- Standard HTML (p, h2, h3, ul, ol, blockquote, hr, img)
- YouTube native embed cards (render as a linked thumbnail). Raw iframes do NOT: they leave a blank gap
- Web fonts from Google Fonts loaded inline

**Subscriber segments:**
- `email_segment=all`: free and paid subscribers
- `email_segment=status:free`: free tier only
- `email_segment=status:-free`: paid subscribers only
- Omit both `newsletter` and `email_segment` for a web publish only, with no email
- Recipient count is lower than subscriber count. Ghost excludes unsubscribed and bounced/suppressed members.

**Member-only content:**
Set `"visibility": "members"` on a post to restrict it to logged-in members. `"visibility": "paid"` restricts to paying subscribers. Default is `"public"`.

**Scheduling for time zones:**
Ghost stores and sends in UTC. If your audience is US-based and you want delivery at 9AM Eastern, set `published_at` to `T14:00:00.000Z` (EST) or `T13:00:00.000Z` (EDT).

**Subject line:**
Ghost uses the post title as the email subject. Keep titles under 60 characters for mobile preview. Avoid ALL CAPS and excessive punctuation — triggers spam filters.

---

## Workflow 9: Ghost + OpenClaw Integration Patterns

How to wire Ghost into agent workflows so publishing becomes automatic.

**Cron-based publishing schedule (opt-in):**
Only if the user asks for it, and after they approve the schedule (gate `automation_opt_in`). Create a cron job in OpenClaw that checks a drafts queue and publishes on a schedule:
```
# Check for scheduled posts every morning
openclaw cron add "ghost-publish-check" "0 9 * * *" "Check Ghost drafts queue and publish any posts due today"
```

In the cron prompt, instruct the agent to:
1. Fetch posts filtered by `status:scheduled` and `published_at` in today's range
2. Verify content looks correct
3. Update status to `published`, with `?newsletter={slug}&email_segment=...` on the query string if newsletter delivery is intended (and approved)

**Memory file for publishing cadence (optional):**
Only if the user wants a local log. Keep a `memory/publishing.md` file that tracks:
```markdown
## Publishing Log
- Last published: 2026-03-16 — "Post Title"
- Next scheduled: 2026-03-23
- Subscriber count: 847 (as of 2026-03-16)
- Total posts: 12
```

Update this after every publish. Use it to avoid gaps and track cadence.

**Ghost as a CMS for other content:**
Ghost pages (not posts) work well as persistent content stores — about pages, landing pages, link-in-bio pages. Create/update via API the same way as posts. Pages don't appear in the feed and don't trigger emails.

**Batch operations from a working file (optional):**
Only if the user wants a local queue. Keep a `memory/ghost-queue.md` with pending posts in structured format:
```markdown
## Queue
- [ ] Title: "Post Title" | Tags: Bitcoin, Essay | Status: draft | Notes: needs intro
- [x] Title: "Published Post" | Published: 2026-03-10
```

Agent reads the queue, drafts or publishes each item, marks done.

---

## Workflow 10: Analytics & Insights

**What the Admin API gives you:**
```bash
# Subscriber count
GET /members/?limit=1
# → meta.pagination.total = total member count

# Active subscribers only
GET /members/?limit=1&filter=subscribed:true

# Post engagement (basic)
GET /posts/{id}/?fields=id,title,email_recipient_filter,email,published_at
# → email.opened_count, email.clicked_count (if email was sent)

# Recent posts with metadata
GET /posts/?limit=10&fields=id,title,published_at,slug,feature_image,tags
```

**What the Admin API does NOT give you:**
- Page views and unique visitors
- Traffic sources / referrers
- Post-level view counts (these are in Ghost's native analytics dashboard only)
- Conversion rates (free → paid)

Ghost's traffic analytics are dashboard-only and not exposed via any API.

**Recommended alternative:**
Privacy note: third-party analytics send visitor activity (pages viewed, referrer, device and approximate location data) to the provider you choose. Adding their tracking script also requires the site owner to edit Ghost code injection by hand. Get the user's approval of the provider and tracking setup, and check any consent or privacy-notice requirements that apply, before enabling tracking.

Use a third-party analytics tool (Plausible, Fathom, or Google Analytics) alongside Ghost. These provide real traffic data via their own APIs and are more reliable long-term. Ghost supports adding custom tracking scripts via Settings → Code injection in Ghost Admin.

**Subscriber growth tracking:**
Poll `/members/?limit=1` on a schedule and log the total to a memory file. Simple, reliable, tells you the most important metric.
```bash
# Run weekly, append to memory/ghost-analytics.md

---

## Workflow 11: Ghost Webhooks + Automation (Zapier / Make / n8n)

Ghost fires outbound webhooks on key events. Opt-in only: set these up only when the user asks, and confirm each webhook target first (gate `automation_opt_in`). The user creates webhooks in Ghost Admin.

**Set up a webhook in Ghost:**
Ghost Admin → Settings → Integrations → Add custom integration → Webhooks tab → Add webhook

**Available webhook events:**
- `post.published` — fires when a post goes live
- `post.unpublished` — fires when a post is taken down
- `member.added` — new subscriber joined
- `member.deleted` — subscriber unsubscribed
- `member.edited` — subscriber updated (tier change, email change)
- `page.published` — page published

**Webhook payload (post.published example):**
```json
{
  "post": {
    "current": {
      "id": "...",
      "title": "Post Title",
      "url": "https://your-site.ghost.io/post-slug/",
      "published_at": "2026-03-16T18:00:00.000Z",
      "tags": [...],
      "feature_image": "https://..."
    }
  }
}
```

**Common automation patterns:**

**n8n — auto-post to Twitter/X when published:**
- Trigger: Webhook node (receives Ghost post.published)
- Action: Twitter node → compose tweet from title + URL
- Add delay node (5 min) to let Ghost CDN cache the post first

**Zapier — notify Slack when new subscriber joins (optional, shares personal data):**
- Trigger: Webhooks by Zapier (catches member.added)
- Action: Slack message to #subscribers channel with member email
- **Privacy disclosure:** the `member.added` payload includes the new member's email address and other member details. This pattern copies that personal data out of Ghost into Zapier and then into Slack, where both providers store it and everyone who can see the Slack channel can read it. Check your privacy notice and any consent requirements before using it.
- **Minimize the data:** default to a count or a redacted identifier (for example "New subscriber joined" or the email domain only). Include the full email address only if the user specifically asks for it and confirms.
- **Explicit confirmation required:** before the user creates this webhook, tell them which fields would be sent, to which providers (Zapier and Slack), which channel receives it, who can see that channel, and how long those services keep the data. Set it up only after the user explicitly says yes to sharing that data with those services. The agent never forwards subscriber emails to Zapier, Slack, or any other third party on its own, and never sets this up automatically.

**Make — cross-post to LinkedIn:**
- Trigger: Webhooks module (post.published)
- Action: HTTP module → LinkedIn API → create post with excerpt + link

**OpenClaw cron as webhook receiver:**
You can point Ghost webhooks at your OpenClaw gateway (if externally accessible) to trigger agent actions directly on publish events.

---

## Workflow 12: SEO & Metadata Control

Ghost exposes full SEO metadata via the Admin API. Control everything programmatically.

**Fields available on posts/pages:**
```json
{
  "posts": [{
    "title": "Post Title",
    "slug": "custom-url-slug",
    "custom_excerpt": "This appears in feed cards and social previews (150 chars max)",
    "meta_title": "SEO Title (overrides post title in <title> tag)",
    "meta_description": "SEO meta description (150-160 chars, appears in search results)",
    "og_title": "Open Graph title (Facebook, LinkedIn share preview)",
    "og_description": "Open Graph description",
    "og_image": "https://url-to-og-image-1200x630.jpg",
    "twitter_title": "Twitter card title",
    "twitter_description": "Twitter card description",
    "twitter_image": "https://url-to-twitter-image.jpg",
    "canonical_url": "https://original-source-if-syndicated.com/post"
  }]
}
```

**Slug rules:**
- Ghost auto-generates slugs from titles — override with `slug` field
- Lowercase, hyphens only, no special characters
- Ghost appends `-2`, `-3` etc. on duplicates
- Changing a slug breaks existing links — set it right the first time or add redirects

**Feature image vs OG image:**
- `feature_image` — shown in the post and feed cards
- `og_image` — used for social sharing previews (defaults to feature_image if not set)
- Recommended: set both explicitly. OG image optimal size: 1200×630px

**Canonical URL:**
Use when syndicating content from another platform. Tells search engines the original source. Prevents duplicate content penalties.
```json
{ "canonical_url": "https://medium.com/original-post-url" }
```

**Batch SEO audit + fix:**
```js
// Fetch all posts missing meta descriptions
const posts = await fetch('/posts/?limit=all&filter=meta_description:null&fields=id,title,slug,custom_excerpt');
// For each: generate meta_description from custom_excerpt or title
// PUT update with meta_description filled
```

---

## Workflow 13: Multi-Site Management

Running more than one Ghost site? Structure credentials and agent workflows to handle both cleanly.

**Multi-site credentials file:**
```json
{
  "sites": {
    "primary": {
      "url": "https://site-one.ghost.io",
      "key": "id:secret"
    },
    "secondary": {
      "url": "https://site-two.ghost.io",
      "key": "id:secret"
    }
  }
}
```

Store at `~/.openclaw/credentials/ghost-sites.json`

**Token generation per site:**
```bash
node -e "
const crypto=require('crypto');
const sites=JSON.parse(require('fs').readFileSync(process.env.HOME+'/.openclaw/credentials/ghost-sites.json','utf8'));
const site=sites.sites['primary']; // change to 'secondary' as needed
const [id,secret]=site.key.split(':');
const h=Buffer.from(JSON.stringify({alg:'HS256',typ:'JWT',kid:id})).toString('base64url');
const n=Math.floor(Date.now()/1000);
const p=Buffer.from(JSON.stringify({iat:n,exp:n+300,aud:'/admin/'})).toString('base64url');
const s=crypto.createHmac('sha256',Buffer.from(secret,'hex')).update(h+'.'+p).digest('base64url');
console.log(JSON.stringify({token:h+'.'+p+'.'+s,url:site.url}));
"
```

**Cross-post the same content to multiple sites:**
```js
const sites = ['primary', 'secondary'];
for (const siteName of sites) {
  const site = config.sites[siteName];
  const token = generateToken(site.key);
  await fetch(`${site.url}/ghost/api/admin/posts/?source=html`, {
    method: 'POST',
    headers: { 'Authorization': `Ghost ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ posts: [postData] })
  });
  await new Promise(r => setTimeout(r, 1000)); // 1s between sites
}
```

**Per-site memory tracking:**
Keep separate publishing logs per site in memory:
```markdown
## Site: Primary (site-one.ghost.io)
- Subscribers: 847
- Last published: 2026-03-16

## Site: Secondary (site-two.ghost.io)
- Subscribers: 234
- Last published: 2026-03-10
```
