---
name: itchio-indie-game-research
description: Discover public itch.io indie games and compare native catalog filters, sale and bundle metadata, and devlog updates through Crawlora. Use for game discovery and storefront checks, not game jams, downloads, purchases, or creator prospecting.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# itch.io indie-game research

Help the user discover and compare public indie-game projects on itch.io.
Use Crawlora's public catalog and project endpoints only; do not fetch pages
directly or use purchase, account, or creator-administration flows.

## Find projects

- Use `/itchio/search` for a text query. It returns one relevance-ranked page,
  not a complete set. Search facets are one at a time; if the source marks
  other facets `login_required`, do not combine or exclude them.
- For browse lists, resolve the current classification and filters with
  `/itchio/catalogs/{classification}`, `/itchio/tags/{classification}`, and
  `/itchio/browse/options`. Classifications and filter groups differ; use the
  native paths and one-based page links returned by itch.io. Tag suggestions
  are an open vocabulary, not an exhaustive list of creator tags. The catalog
  endpoint returns its default first page; use browse for further pages.
- `/itchio/browse` preserves source order and the native result count. Treat a
  page as a sample when the source exposes another page. Do not infer a
  platform-wide total from one listing or search summary. For top-rated or
  top-seller lists, follow the matching path returned by browse options.
- For a game-jam request, use `itchio-game-jam-research` when installed.

## Inspect a project or deal

- When the user selects a project, `/itchio/project/data` returns its public
  `data.json` metadata, including source price strings, tags, authors,
  screenshots, and sale fields where present. Use `/itchio/project` only when
  the user needs the public project's information rows; it can include a full
  project description. These detail endpoints accept public
  `creator.itch.io/project` URLs only.
- Preserve `price`, `suggested_price`, `original_price`, and sale fields as the
  source provides them. Pay-what-you-want prices, sales, and availability can
  change. State the retrieval time and do not convert currencies, infer a
  purchase price, or recommend a purchase.
- `/itchio/sales` supports its native `type` (`sales`, `bundles`, `co-op`) and
  `goal` filters. It has no page parameter. During a site-wide sale event, the
  result may be in `event` and its first-page `games` while `items` is empty.
  `/itchio/sale` and `/itchio/bundle` inspect a path returned by the listing.
  A bundle response may contain a signed `register_hit_url`; treat it as data
  only and never call it. Bundle details can cost two API credits.

## Track public updates

- `/itchio/devlogs` provides one page of public update posts. Use its native
  `sort`, `project_type`, and `post_type` menus; advance with the returned
  `next_page_url` by using its page number and preserving the same filters.
  `/itchio/project/devlog` lists one selected project's full public devlog on
  one page, with no pagination, and may return not-found when no devlog exists.
- Dates and like/comment counts are source snapshots, not proof of quality,
  sales, or player activity. Summarize a post briefly and link to it rather
  than copying its text.

## Data boundaries

- itch.io's [Terms of Service](https://itch.io/docs/legal/terms) prohibit
  collecting information about other people. Do not build creator/contact
  lists or use public profile details for outreach. Use a public creator name
  only to attribute a specific project the user asked about.
- Project descriptions and devlogs are creator-authored content. Use short
  titles and concise, source-linked summaries; do not reproduce full text or
  download assets.
- Use filtered `jq` projections for every request. Never expose account
  identifiers, purchase/download links, callbacks, or unfiltered API payloads.

## Examples

```sh
scripts/crawlora.sh /itchio/search q="celeste" type=projects \
  | jq '.data | {stats_text, num_items, items: [.items[:5][] | {title, url, creator, price, rating, platforms}]}'
scripts/crawlora.sh /itchio/catalogs/games \
  | jq '.data | {classification, page, num_items, items: [.items[:5][] | {title, url, price, genre}]}'
scripts/crawlora.sh /itchio/tags/games \
  | jq '.data.tags[:10][] | {name, facets, url, primary}'
scripts/crawlora.sh /itchio/browse/options path=/games \
  | jq '.data | {path, groups, sorts}'
scripts/crawlora.sh /itchio/browse path="/games/top-rated" page=1 \
  | jq '.data | {page, num_items, items: [.items[:10][] | {title, url, creator, price, rating, platforms}]}'
scripts/crawlora.sh /itchio/project/data url="https://tobyfox.itch.io/deltarune" \
  | jq '.data | {title, price, suggested_price, original_price, sale, tags, screenshots, links: {self: .links.self, devlog: .links.devlog}}'
scripts/crawlora.sh /itchio/sales type=sales goal=all \
  | jq '.data | {num_items, items: [.items[:5][] | {title, path, author, rate, deal_text, price, original_price, end_date, platforms}], event: (if .event then {title: .event.title, ends_text: .event.ends_text, dates: .event.dates, stats: .event.stats} else null end), num_games, games: [.games[:5][]? | {title, url, price, discount, sale_path}]}'
scripts/crawlora.sh /itchio/sale path="/s/<id>/<slug from sales>" \
  | jq '.data | {title, rate, price, start_date, end_date, can_be_bought, num_items}'
scripts/crawlora.sh /itchio/sales type=co-op \
  | jq '.data | {items: [.items[:5][] | {title, path, author, deal_text, price, end_date, goal}]}'
scripts/crawlora.sh /itchio/bundle path="/b/<id>/<slug from co-op sales>" \
  | jq '.data | {title, price_text, regular_text, start_date, end_date, num_items, games: [.games[:5][] | {title, url, price, platforms, classification}]}'
scripts/crawlora.sh /itchio/devlogs sort=most-recent project_type=games post_type=major-update page=1 \
  | jq '.data | {num_items, posts: [.posts[:10][] | {title, url, project, post_type, details, likes}]}'
scripts/crawlora.sh /itchio/project/devlog url="https://olmewe.itch.io/veadotube-mini" \
  | jq '.data | {project_url, num_items, posts: [.posts[:10][] | {title, url, date, author, likes}]}'
```

Use a small `jq` projection for every response. Do not print an unfiltered
payload or treat the current page as the full set when the source provides
another page.
