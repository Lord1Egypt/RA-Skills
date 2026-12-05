---
name: wattpad-story-research
description: Discover and compare public Wattpad serial-fiction stories using story and chapter metadata through Crawlora. Use only for personal, noncommercial reading discovery; not for chapter-text extraction, commercial market research, or author outreach.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Wattpad story research

Help a reader find a small set of Wattpad stories by keyword, category, and
language, then compare their returned completion status and publication dates.
Compare only public metadata; this skill does not retrieve or summarize chapter
text.

## Platform limits

- Wattpad's [Terms of Service](https://policies.wattpad.com/terms) prohibit
  automated crawling and commercial use. This skill does not grant permission
  or alter those terms. Keep the workflow personal and noncommercial; do not use
  results for market research, advertising, prospecting, or author outreach.
- Respect Wattpad's `allowCrawler` and private-profile opt-outs. Story search
  results do not expose that setting, so verify each candidate author with
  `/wattpad/user` before fetching or using story details. A failed, private, or
  opted-out profile check means skip that candidate without reporting its story
  details.
- The API's user-profile response contains personal attributes and unredacted
  bios. Use the helper piped through `jq` to return only a success boolean from
  that check; never display or store the profile payload, bio, email, location,
  social IDs, or other personal attributes.
- Do not retrieve, quote, translate, summarize, or reproduce chapter text. Do
  not use part comments, reader identities, reading lists, or login-gated
  features. Story descriptions and titles are user-generated copyrighted text;
  show short titles and metadata, and direct the reader to the Wattpad page for
  the work itself.

## Find a story

1. Discover current category and language IDs with `/wattpad/categories` and
   `/wattpad/languages`; do not guess IDs from a past request.
2. Search a focused phrase with `/wattpad/search`. At least one of `query`,
   `filter` (`hot`, `new`, or `featured`), `category`, or `language` is
   required. The API ignores several tempting filters, including `completed`,
   `tags`, `sort`, and `lastUpdated`; do not present them as supported filters.
3. Keep the initial page small (for example, five stories). Use a `jq`
   projection that outputs only each candidate's story ID and author username;
   do not expose titles, descriptions, or counters until its author passes the
   opt-out check.
4. Check each distinct author whose stories you plan to use, keeping ordinary
   requests to a small set (for example, up to three authors). A successful
   `/wattpad/user` response means the API permits access to the profile; a 403,
   404, or request error means skip the author's stories. Never bypass the
   author's setting or retry through a different endpoint.
5. For each allowed candidate, fetch `/wattpad/story` with the returned story
   ID. Use a small `jq` projection for title, story URL, completion status,
   language, category IDs, tags, chapter count, vote/read/comment counters, and
   publication dates. Exclude descriptions, covers, author bios, and profile
   fields.

## Compare stories

- `/wattpad/story` gives the story's aggregate counters and `last_published_at`;
  prefer that timestamp over `modified_at` when describing the newest chapter.
- `parts` is the story's chapter count. Do not infer reader retention, chapter
  completion, or readership drop-off from aggregate story counters.
- Wattpad's recommendations endpoint is intentionally not used here: it can
  return further stories without an opt-out check for each recommended author.
- Story search and browsing can return short or empty pages because Wattpad
  filters after paging. Advance with the returned `next_offset`, not the number
  of stories received. Search with `query` can page to a higher offset than
  browse; browse without `query` is capped at 1,500.
- Do not call a Wattpad result list exhaustive. State the query, supported
  filters, page/offset, sample size, retrieval time, and the number of author
  opt-out checks that passed or failed.

## Examples

```sh
scripts/crawlora.sh /wattpad/categories \
  | jq '.data.categories[] | {id, name_english}'
scripts/crawlora.sh /wattpad/languages \
  | jq '.data.languages[] | {id, name}'
scripts/crawlora.sh /wattpad/search query="slow-burn fantasy" filter=hot language=1 limit=5 \
  | jq '.data | {total, next_offset, candidates: [.stories[] | {id, author_username: .author.username}]}'
if scripts/crawlora.sh /wattpad/user username="<author_username>" 2>/dev/null \
  | jq -e '.data.user.username != null' >/dev/null; then
  echo "author profile is available; use this story's metadata"
else
  echo "author profile is private, opted out, or unavailable; skip this story"
fi
scripts/crawlora.sh /wattpad/story story_id="<allowed_story_id>" \
  | jq '.data.story | {id, title, url, votes, reads, comments, parts, completed, mature, language, category_ids, tags, created_at, last_published_at}'
```

Use the bundled helper with `jq` projections for every request. Do not call raw
Wattpad MCP tools, do not print unfiltered responses, and never use the helper
against the chapter-text or comments endpoints.
