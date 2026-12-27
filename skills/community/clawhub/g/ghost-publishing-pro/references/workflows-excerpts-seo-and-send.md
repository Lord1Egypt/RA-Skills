# Ghost Publishing Workflows, part 4 of 4: excerpts, GSC indexing repair, newsletter for an already-published post

Credentials, gates and shared rules are in SKILL.md and references/workflows-publishing.md.

---

## Workflow 16: Batch Custom Excerpt Push

Use case: Your Workflow 14 audit returned a long list of posts with no custom excerpt. This workflow writes excerpts to all of them in a single batch operation — no browser, no copy-paste, no per-post editing.

Proven in production: 65 posts updated in one run on josephvoelbel.com. Required no npm packages — pure Node.js built-ins and Python.

### Why excerpts matter

Ghost's `custom_excerpt` field controls three surfaces simultaneously:
- **Feed cards** — the preview text below the post title on your homepage and tag pages
- **Social sharing previews** — og:description when the post is shared on Twitter/LinkedIn/iMessage
- **Client-side search** — Ghost's search indexes `custom_excerpt`, not the full post body. If a keyword only lives in the body, the post won't surface in search. The excerpt is the search surface.

Empty excerpts mean weak social previews and invisible posts in your own site search.

### Hard limit: 300 characters

Ghost's `custom_excerpt` field has a hard cap of **300 characters**. The API will silently accept longer strings in some versions but the field is truncated on save. Any excerpt over 300 characters will fail with a validation error or be cut off mid-sentence.

Build your excerpts to fit. Target 200–280 characters for clean previews across all surfaces.

### Step 1: Build your excerpt map

Prepare a JSON file mapping post slugs to excerpts. Slugs are the source of truth — not titles, not IDs. If a slug doesn't match exactly, the update silently skips it.

```json
[
  { "slug": "your-post-slug", "excerpt": "Your excerpt text here — under 300 characters." },
  { "slug": "another-post-slug", "excerpt": "Another excerpt." }
]
```

Save as `excerpts.json`. Run a character count check before proceeding:

```python
import json

with open('excerpts.json') as f:
    entries = json.load(f)

over_limit = [(e['slug'], len(e['excerpt'])) for e in entries if len(e['excerpt']) > 300]
if over_limit:
    print(f"{len(over_limit)} entries over 300 chars:")
    for slug, length in over_limit:
        print(f"  {slug}: {length} chars")
else:
    print("All excerpts within 300-char limit.")
```

Fix any over-limit entries before running the push. Truncating mid-sentence is better than a failed API call — end at a clause boundary.

### Step 2: Fetch post IDs by slug

Ghost's PUT endpoint requires the post ID, not the slug. Fetch the full post list first and build a slug → ID map.

```python
import json, time, urllib.request
from pathlib import Path

creds = json.loads(Path.home().joinpath('.openclaw/credentials/ghost-admin.json').read_text())
BASE = creds['url'].rstrip('/')

import hmac, hashlib, base64, struct
from datetime import datetime, timezone

def make_token(key):
    key_id, secret = key.split(':')
    header = base64.urlsafe_b64encode(json.dumps({'alg':'HS256','typ':'JWT','kid':key_id}).encode()).rstrip(b'=').decode()
    now = int(datetime.now(timezone.utc).timestamp())
    payload = base64.urlsafe_b64encode(json.dumps({'iat':now,'exp':now+300,'aud':'/admin/'}).encode()).rstrip(b'=').decode()
    sig_input = f'{header}.{payload}'.encode()
    sig = base64.urlsafe_b64encode(hmac.new(bytes.fromhex(secret), sig_input, hashlib.sha256).digest()).rstrip(b'=').decode()
    return f'{header}.{payload}.{sig}'

def api_get(path):
    req = urllib.request.Request(f'{BASE}{path}', headers={'Authorization': f'Ghost {make_token(creds["key"])}'})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

# Fetch all published posts — paginate until done
slug_to_post = {}
page = 1
while True:
    data = api_get(f'/ghost/api/admin/posts/?limit=15&page={page}&status=published&fields=id,slug,updated_at')
    for post in data.get('posts', []):
        slug_to_post[post['slug']] = post
    if not data.get('meta', {}).get('pagination', {}).get('next'):
        break
    page += 1
    time.sleep(0.3)

print(f'Fetched {len(slug_to_post)} published posts.')
```

### Step 3: Push excerpts

```python
import urllib.error

excerpts = json.loads(Path('excerpts.json').read_text())

updated = 0
skipped = 0
failed = []

for entry in excerpts:
    slug = entry['slug']
    excerpt = entry['excerpt']

    if slug not in slug_to_post:
        print(f'  SKIP (not found): {slug}')
        skipped += 1
        continue

    post = slug_to_post[slug]
    post_id = post['id']
    updated_at = post['updated_at']

    payload = json.dumps({'posts': [{'custom_excerpt': excerpt, 'updated_at': updated_at}]}).encode()
    req = urllib.request.Request(
        f'{BASE}/ghost/api/admin/posts/{post_id}/',
        data=payload,
        method='PUT',
        headers={
            'Authorization': f'Ghost {make_token(creds["key"])}',
            'Content-Type': 'application/json'
        }
    )
    try:
        with urllib.request.urlopen(req) as r:
            r.read()
        print(f'  OK: {slug}')
        updated += 1
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f'  FAIL ({e.code}): {slug} — {body[:120]}')
        failed.append(slug)

    time.sleep(0.5)  # 500ms between calls — stay under rate limit

print(f'\nDone. Updated: {updated} | Skipped (slug not found): {skipped} | Failed: {len(failed)}')
if failed:
    print('Failed slugs:', failed)
```

### Reading the output

- **OK** — excerpt written successfully
- **SKIP (not found)** — the slug in your JSON doesn't match any published post. Common causes: post is a draft, post was deleted, slug changed since your audit. These are safe to ignore or investigate separately.
- **FAIL (422)** — usually a character count violation. Check the excerpt length for that slug.
- **FAIL (409)** — `updated_at` conflict. Another process touched the post between your fetch and your PUT. Re-fetch and retry.

### Pitfalls

- **300-character hard cap** — validate before you run. A batch of 79 where 19 fail on character count wastes the run and leaves your site in a half-updated state. Run the character count check in Step 1. Fix everything first, then push.
- **Slug mismatches are silent** — the script reports them as SKIP, not ERROR. Skipped slugs need a manual slug lookup — fetch the post by title search or browse Ghost Admin to confirm the real slug.
- **Don't use post IDs from a cached fetch** — if there's any gap between when you fetched post metadata and when you run the push, some `updated_at` values may be stale. For large batches (50+ posts), re-fetch immediately before the PUT loop or regenerate `updated_at` per post inline.
- **500ms delay is not optional** — Ghost will 429 on rapid successive PUTs. The delay keeps you under the rate limit on Ghost Pro hosting.
- **Custom excerpts drive client-side search** — if you're writing excerpts to fix search gaps, include the keywords you want to rank for. Ghost's search indexes this field verbatim. An excerpt that doesn't contain the keyword still won't surface the post in search for that term.

---

## Workflow 17: GSC → Ghost Indexing & SEO Repair Loop

Use case: Google Search Console is showing coverage gaps — pages discovered but not indexed, crawled but skipped, or redirect errors from a platform migration. This workflow walks the triage and repair process specifically for Ghost sites.

Proven in production: ran this loop on josephvoelbel.com after a Squarespace migration left 18+ URLs unindexed. Traffic increased measurably in the weeks following.

This workflow assumes you have GSC access already configured for your domain. It does not cover GSC authentication setup.

---

### Step 1: Pull the coverage report

In Google Search Console: **Index → Pages** (or Coverage in older GSC UI).

Four buckets matter:

| Bucket | What it means | Priority |
|---|---|---|
| **Valid** | Indexed and serving | Baseline — protect these |
| **Discovered — currently not indexed** | Google knows the URL exists but hasn't crawled it yet | Low urgency — internal links accelerate this |
| **Crawled — currently not indexed** | Google visited and actively decided to skip | High priority — Google made a judgment call |
| **Excluded** | Intentionally or structurally excluded | Triage: is it intentional? |

Export the **Crawled — currently not indexed** list first. That's where the leverage is.

---

### Step 2: Classify the URL list

Not every unindexed URL is a problem. Classify before acting.

**Category A — System/feed URLs (ignore):**
- `/rss/`, `/rss.xml`, `?format=rss` — feed URLs, shouldn't be indexed
- `/favicon.ico`, `/sitemap.xml` — binaries/feeds, not pages
- `/ghost/` — admin path, correctly blocked by robots.txt

**Category B — Migration ghosts (let die):**
If you migrated from Squarespace or WordPress, you'll likely see old platform URLs:
- `/blog/tag/SomeTag` — Squarespace tag pages redirected to Ghost tag pages that may not exist
- `/blog/category/Philosophy` — WordPress category pages
- Dated paths like `/2015/11/11/slug` that redirect into the void

Google will drop these naturally as it follows redirects and hits 404s. No action needed unless you want to explicitly 410 them.

**Category C — Actual posts (fix these):**
Real content Google visited and chose not to index. Common causes:
- Post is too short or thin
- No internal links pointing to it
- Duplicate content (canonical issue)
- `?format=amp` URL variant that your redirect rule doesn't handle cleanly

For each Category C URL, verify the post exists and is published on Ghost:

```bash
# Quick check: fetch post by slug from Ghost API
TOKEN=... # generate JWT
SLUG="your-post-slug"
RESP=$(curl -s "{url}/ghost/api/admin/posts/slug/${SLUG}/?fields=id,title,slug,status" \
  -H "Authorization: Ghost ${TOKEN}")
python3 -c "import json,sys; p=json.loads(sys.argv[1])['posts'][0]; print(p['status'], p['title'])" "$RESP"
```

---

### Step 3: Ghost-specific redirect issues

Migrations leave redirect chains. Ghost's redirect system has two hard constraints:

**The API blocks redirect writes.** `POST /ghost/api/admin/redirects/upload/` returns `403` for integration tokens. Redirect rules must be uploaded manually:

> Ghost Admin → Settings → Labs → Redirects → upload a JSON file

Redirects file format:
```json
[
  {"from": "/blog/old-slug", "to": "/new-slug", "permanent": true},
  {"from": "/blog/tag/(.*)", "to": "/tag/$1", "permanent": true}
]
```

**AMP URLs survive redirect rules.** A redirect from `/blog/slug` → `/slug` will not strip `?format=amp`. If GSC shows `?format=amp` variants as unindexed, add an explicit rule:
```json
{"from": "/blog/(.*)\\?format=amp", "to": "/$1", "permanent": true}
```

**Redirect chains break indexing.** If A→B→C, Google may stop following at B. Audit your redirects file for chains — every rule should point directly to the final destination.

---

### Step 4: Fix Ghost tag page indexing

Ghost includes tag pages in its sitemap by default. Tag pages are thin, low-signal content — they compete with your real posts for indexing budget and rarely rank.

**Add noindex to tag pages via your theme:**

In your `tag.hbs` template:
```handlebars
{{! In the <head> section }}
<meta name="robots" content="noindex, follow">
```

This tells Google to ignore the tag page but still follow links from it to your real posts. Real posts keep getting discovered. Tag pages stop competing.

**Remove tag pages from your sitemap** via `routes.yaml` (Ghost Admin → Labs → Routes upload). This step is optional, and the site owner does it by hand in Ghost Admin.

> **Warning: `routes.yaml` controls your live URLs.** Ghost's Routes upload **replaces the entire file**; it does not merge. If a replacement file leaves out existing custom collections, channels, or routes (for example `/podcast/`, `/newsletter/`, or custom landing pages), those routes are lost and their URLs can start returning 404.

Safe procedure, in order:

1. **Download and back up the existing file first.** In Ghost Admin → Settings → Labs → Routes, download the current `routes.yaml` and save a dated backup copy (for example `routes.backup-YYYY-MM-DD.yaml`). If no download is offered, copy the current routes text into a backup file. Do not continue without a backup.
2. **Merge, never replace.** Start from the downloaded file and make only the tag-page change inside it. Keep every existing `routes:`, `collections:`, and `taxonomies:` entry, including custom routes. Comment out only the `tag:` line under `taxonomies:`, and leave `author:` and everything else as it was.
3. **Show the diff.** Compare the merged file with the backup and show the owner exactly which lines change and which URLs they affect.
4. **Get explicit confirmation.** Upload only after the owner has seen the diff and explicitly said yes to this upload. Without that yes, stop.
5. **Upload and verify.** The owner uploads the merged file in Ghost Admin → Labs → Routes, then opens a few live URLs (the home page, a post, and each custom route) to confirm they still load. To undo, re-upload the backup file.

The example below shows the shape of a default `routes.yaml` only. Do not upload it as-is on a site that has any custom routes; merge the change into the downloaded file instead.

```yaml
routes:
collections:
  /:
    permalink: /{slug}/
    template: index
taxonomies:
  tag: /tag/{slug}/        # comment out only this line to exclude tag pages from the sitemap
  author: /author/{slug}/  # keep as-is unless you also want author pages excluded
```

---

### Step 5: Submit real posts for indexing

For every Category C URL that represents a real post you want indexed:

1. Open GSC → **URL Inspection**
2. Paste the URL
3. Click **Request Indexing**

GSC will queue it for a Googlebot crawl, typically within days. You can submit one URL at a time — no batch submit exists in the UI.

**What makes a URL worth submitting:**
- It's a real published post with substantive content
- It has at least one internal link pointing to it from another indexed page
- It has a custom excerpt and meta description (Workflow 12)
- It's not thin content (under ~300 words with no unique angle)

Don't submit system URLs, tag pages, or thin placeholder posts — they'll be skipped again.

---

### Step 6: Accelerate indexing with internal links

The fastest lever for "Discovered but not indexed" pages is internal links from pages Google already trusts.

Identify your highest-traffic posts via Workflow 10 or Ghost Admin analytics. Add a "Related reading" or "Continue reading" section to those posts linking to your newer, unindexed content.

The Ghost API approach (see Workflow 16 pattern):
```python
# Fetch your top posts by view count
# For each: append a read-next block (see SKILL.md — Read-Next Pattern)
# The block links to 2-3 newer posts you want indexed
# PUT the updated post back
```

Even 2–3 internal links from high-authority pages to an unindexed post can move it from "Discovered" to "Indexed" within Google's next crawl cycle.

---

### Step 7: Triage "Crawled — currently not indexed" (the hard cases)

These are posts Google visited and actively chose not to index. That's a content judgment, not a crawl issue. Fix at the source:

| Cause | Fix |
|---|---|
| Thin content (under 400 words, low signal) | Expand the post or redirect it to a stronger related post |
| No unique angle | Differentiate the content — what does this post say that no other page says? |
| Duplicate content | Set canonical URL (Workflow 12) pointing to the definitive version |
| Orphaned (no inbound links) | Add internal links from indexed pages (Step 6) |
| Old placeholder from migration | 301 redirect to the closest live post, or leave it to drop naturally |

For posts you care about ranking: improve them, add internal links, then Request Indexing again (Step 5).

For posts that are genuinely low-value: either delete and redirect, or accept they won't rank and stop spending indexing budget on them. Any deletion needs the user's explicit yes first (gate `delete_confirmation`): show the post ID and title, and offer unpublishing (set status to draft) as the reversible alternative.

---

### GSC → Ghost repair: the recurring loop

This isn't a one-time fix. Run it quarterly:

1. Pull coverage report — check for new Crawled-not-indexed entries
2. Triage new entries by category
3. Submit real posts for indexing after any content improvement
4. Check redirect file for chains (anything pointing to a URL that also redirects)
5. Confirm tag pages are still noindexed after any theme updates

### Pitfalls

- **Redirect uploads overwrite the entire file** — Ghost's Labs upload replaces, not appends. Always download the existing redirects JSON first, edit it, then re-upload the full file.
- **Routes uploads overwrite the entire `routes.yaml`** — same rule: download and back up the existing file, merge your change into it so existing routes are kept, show the diff, and upload only after the owner's explicit yes (Step 4).
- **AMP variants survive simple redirect rules** — add explicit rules for `?format=amp` and `?format=json` if GSC shows them.
- **"Discovered but not indexed" is a waiting game** — submitting these via URL Inspection rarely helps. Internal links are faster. Don't burn GSC's submission quota on pages that just need to be crawled naturally.
- **GSC data lags 2–3 days** — a redirect fix you deployed today won't show as resolved until Google re-crawls and GSC processes it. Check back in a week before deciding a fix didn't work.
- **Tag page noindex requires a theme change** — this means re-uploading your Ghost theme via Admin → Design → Upload. If you're on a paid Ghost theme, test on a staging site first.

---

## Workflow 18: Send a Newsletter for an Already-Published Post

Proven in production on 2026-10-13 (Ghost Pro, integration key only, no browser or staff session).

**Use when:** a post went live without the email. Ghost hides "send as email" after publishing, and integration keys get 403 on `/emails/`.

**Why it works:** Ghost creates and sends the email on the draft → published transition. The integration key may perform that transition. Reverting to draft and republishing with the newsletter on the query string triggers the send, and keeping the original `published_at` preserves the slug, URL and date.

**Preconditions (gate):**
- The post has never been emailed. `GET /posts/{id}/?include=email` shows `email: null`. Ghost won't send a post twice.
- The user has explicitly approved this send. It is irreversible and reaches every member in the segment.
- Accept that the post is offline for a few seconds between steps 2 and 3.

**Steps:**
1. **Back up and capture.** Fetch the post and save the JSON. Record `published_at` and `updated_at`.
   ```
   GET /posts/{id}/?include=email,newsletter
   ```
2. **Revert to draft.**
   ```
   PUT /posts/{id}/
   {"posts":[{"status":"draft","updated_at":"<current updated_at>"}]}
   ```
3. **Republish with the newsletter on the query string,** keeping the original publish date. Use the `updated_at` returned by step 2.
   ```
   PUT /posts/{id}/?newsletter={newsletter_slug}&email_segment=all
   {"posts":[{"status":"published","published_at":"<original published_at>","updated_at":"<updated_at from step 2>"}]}
   ```
4. **Verify.**
   - `GET /posts/{id}/?include=email`: `email.status` should be `pending`, `submitted` or `sending`, and the record should include `email_count`, `subject` and `recipient_filter`.
   - The live URL returns 200, with the same slug and date.
   - Re-check after about a minute for `delivered_count` and `failed_count`.

**Pitfalls:**
- Each PUT needs that moment's `updated_at`. Reusing step 1's value in step 3 returns 409.
- Pass the newsletter **slug** (`GET /newsletters/`), not its display name or ID.
- Put `newsletter` and `email_segment` on the query string. That is the route verified in production.
- The email is rendered from the post content through the newsletter template. Custom HTML previews built elsewhere are not used.
- `email_count` will be below the subscriber total. Ghost excludes unsubscribed and suppressed addresses.
- If step 3 fails, the post is left as a draft. Republish it with no query params to restore it, then diagnose.
