# gaming-research — endpoint reference

> Generated from `scripts/tools.json` by `scripts/generate.mjs` — do not edit by hand.

Endpoints this skill uses, grouped by platform. Call them via `scripts/crawlora.sh` (see SKILL.md).

All paths are relative to the API base `https://api.crawlora.net/api/v1` and require the header `x-api-key: $CRAWLORA_API_KEY`. Path params like `{id}` are substituted into the URL; `GET` params go in the query string; `POST` params go in a JSON body.

**89 endpoints across 3 platform group(s).**

## Steam (75)

### `steam_achievements`

- **HTTP:** `GET /steam/achievements`
- **What:** Get global achievement completion percentages for a Steam app. Returns the global unlock percentage for each of an app's achievements, sorted most-unlocked first. Apps without global achievement stats return an empty list.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_app`

- **HTTP:** `GET /steam/app`
- **What:** Get Steam store details for an app. Returns store metadata for a single Steam app (title, type, price, developers/publishers, platforms, genres, categories, release date, metacritic, recommendation and achievement counts). cc selects the store region (and price currency) and l the text language. filters is a comma-separated subset of allowed fields to shrink the payload.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `cc` (string, optional) — Store country code (ISO, selects currency); `filters` (string, optional) — Comma-separated fields: basic, price_overview, developers, publishers, categories, genres, release_date, platforms, metacritic, achievements, screenshots, movies, recommendations, controller_support, dlc, short_description, supported_languages, packages, package_groups, ratings, content_descriptors, background; `l` (string, optional) — Language code

### `steam_app_depots`

- **HTTP:** `GET /steam/app/depots`
- **What:** List a Steam app's depots, branches and builds. Returns the depots and branches of one Steam app. Each branch has its current build id, update time and whether it needs a password. Each depot has its platforms, language, architecture, the DLC it belongs to, and for every branch the manifest id with its installed and download size. Keep one branch with branch.
- **Params:** `appid` (string, **required**) — Numeric Steam app id, e.g. 1158310; `branch` (string, optional) — Branch name, e.g. public. Keeps that branch only and the depots with a build on it. Default every branch

### `steam_app_dlc`

- **HTTP:** `GET /steam/app/dlc`
- **What:** List the DLC of a Steam app with store details. Returns the DLC Steam's store lists for one app, in Steam's order, each with its store item: name, release date, review summary and price in the chosen country's currency. Apps without DLC return an empty list. dlc_appids repeats the ids Steam listed; unavailable names any the store returned no item for.
- **Params:** `appid` (string, **required**) — Numeric Steam app id of the base game; `cc` (string, optional) — Store country code (ISO) that selects the price currency; `count` (integer, optional) — Most DLC to return, 1-100; `l` (string, optional) — Steam store language name

### `steam_app_events`

- **HTTP:** `GET /steam/app/events`
- **What:** List every post on a Steam app's news hub. Returns every kind of post on one Steam app's news hub, newest first: news, in-game events, broadcasts, updates, releases and sales. Each has its category, publish and edit times, full text, language, votes and comment count. Filter by category or earliest day, and page back with cursor. For updates only, with their size, use /steam/app/updates.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `category` (string, optional) — Kind of post, as Steam's own news hub groups them; `count` (integer, optional) — Posts per page; `cursor` (string, optional) — next_cursor of the previous page, to read older posts; `l` (string, optional) — Steam language name; an untranslated post keeps the developer's language; `maxlength` (integer, optional) — Maximum body length in characters; omit for the full text; `since` (string, optional) — Earliest day (UTC), YYYY-MM-DD; older posts are left out

### `steam_app_followers`

- **HTTP:** `GET /steam/app/followers`
- **What:** Get how many people follow a Steam game. Returns the follower count of one Steam game, read from the game's official group on Steam Community, with the followers online, in a game and in the group's chat now, and the group's name, description and pictures. A DLC or an app without a group returns not found.
- **Params:** `appid` (string, **required**) — Numeric Steam app id of a game

### `steam_app_info`

- **HTTP:** `GET /steam/app/info`
- **What:** Get the Steam client record of an app. Returns what the Steam client itself knows about one app: type, release state, developers, publishers, franchises, platforms, install folder, launch options, tags, categories, languages, DLC ids, review score, ratings, achievements and Deck compatibility. It covers games, DLC, demos, tools, servers and hardware, including apps without a store page. Everything else in the record is in record. For store text, prices and pictures, use /steam/app.
- **Params:** `appid` (string, **required**) — Numeric Steam app id, e.g. 1245620

### `steam_app_media`

- **HTTP:** `GET /steam/apps/{appid}/media`
- **What:** Browse public Steam app screenshots, artwork, or videos. Lists one public Steam app-hub media page. Type, source sort values, pagination and search mirror Steam's own app community page. Use steam_app_media_discovery for the exact type and sort values.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `page` (integer, optional) — Source page p; `sort` (string, optional) — Source browsefilter value from discovery; `term` (string, optional) — Optional Steam searchText filter; `type` (string, **required**) — App-hub media type

### `steam_app_media_discovery`

- **HTTP:** `GET /steam/apps/{appid}/media/discovery`
- **What:** Discover public Steam app-hub media filters. Reads one app-hub media page and returns the public screenshots, artwork and video tabs, Steam's source browsefilter values, and the page size shown by the page.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_app_updates`

- **HTTP:** `GET /steam/app/updates`
- **What:** Get a Steam app's updates and patch notes. Returns the update posts of one Steam app, newest first: small updates and patch notes, regular updates and major updates, the same posts as the Updates view of Steam's news hub. Each has its type, publish and edit times, full text, language, votes, comment count and, where the developer linked one, the build id. Filter by type, patch-note tag or earliest day, and page back with cursor. For every kind of post, including news and events, use /steam/app/events.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `count` (integer, optional) — Updates per page; `cursor` (string, optional) — next_cursor of the previous page; `l` (string, optional) — Steam language name; an untranslated update keeps the developer's language; `maxlength` (integer, optional) — Maximum body length in characters; omit for the full text; `patch_notes_only` (boolean, optional) — Keep only posts the developer tagged as patch notes; `since` (string, optional) — Earliest day as YYYY-MM-DD (UTC); `type` (string, optional) — Update size

### `steam_bundle`

- **HTTP:** `GET /steam/bundle`
- **What:** Get a Steam bundle with its price and apps. Returns one Steam store bundle: its price in the chosen country with the bundle and combined discounts, whether it is sold only as a whole, and every app in it with that app's own price. The bundle id is the number in a store.steampowered.com/bundle/ URL. A bundle that is not sold in the country returns not found.
- **Params:** `bundleid` (string, **required**) — Numeric Steam bundle id; `cc` (string, optional) — Store country code (ISO) that selects the prices; `l` (string, optional) — Steam store language name

### `steam_catalog`

- **HTTP:** `GET /steam/catalog`
- **What:** Query the Steam store catalog by any filters. Queries the whole Steam catalog with any mix of filters: item type, release state and dates, community tags, store categories, price, discount and when it ends, review rating, Steam Deck rating, platforms, content descriptors, parent game and modded game. Order by top sellers, most wishlisted, most played, rating, release date, name or app id. Each title has its price, reviews, release, tags, platforms and pictures. Upcoming games and ending discounts are the two common uses beyond /steam/category.
- **Params:** `any_tags` (string, optional) — Comma-separated community tag ids; a title must have at least one; `categories` (string, optional) — Comma-separated store category ids, such as features and player modes; a title must have every one. Find ids with /steam/categories; `cc` (string, optional) — Store country code (ISO) that sets prices and regional rankings. Default us; `content_descriptors` (string, optional) — Comma-separated content descriptor ids to require: 1 some nudity or sexual content, 2 frequent violence or gore, 3 adult only sexual content, 4 frequent nudity or sexual content, 5 general mature content; `count` (integer, optional) — Titles per page, 1-100. Default 25; `deck` (string, optional) — Comma-separated Steam Deck ratings to include: verified, playable, unsupported; `discount_ends_within` (integer, optional) — Only titles whose discount ends within this many hours, 1-168; `exclude_content_descriptors` (string, optional) — Comma-separated content descriptor ids to leave out (see content_descriptors); `exclude_tags` (string, optional) — Comma-separated community tag ids; a title must have none; `l` (string, optional) — Steam store language name for names. Default english; `min_discount` (integer, optional) — Smallest current discount, 1-100 percent; `min_rating` (string, optional) — Lowest review rating: overwhelmingly_negative, very_negative, negative, mostly_negative, mixed, mostly_positive, positive, very_positive or overwhelmingly_positive. Leaves out titles without enough reviews; `mod_for_appid` (string, optional) — Only mods made for this game. Set types=mod; `parent_appid` (string, optional) — Only items that belong to this app, such as its DLC, demos and soundtracks. Set types=all or name the kinds; `platforms` (string, optional) — Comma-separated platforms: windows, mac, linux. A title must run on at least one; `price` (string, optional) — Price filter: any, free or paid. Default any; `released_from` (string, optional) — Earliest release day (UTC), YYYY-MM-DD. A future day works for upcoming titles; `released_to` (string, optional) — Latest release day (UTC), YYYY-MM-DD; `sort` (string, optional) — Order: top_sellers (by revenue in the country), global_top_sellers, most_wishlisted, most_played, highest_rated, lowest_rated, newest, name or appid. Default top_sellers; `start` (integer, optional) — Zero-based offset. Default 0; `state` (string, optional) — Release state: released, coming_soon or all. Default released, or all when a release date is given; `tags` (string, optional) — Comma-separated community tag ids; a title must have every one. Find ids with /steam/tags/list; `types` (string, optional) — Comma-separated kinds to include: game, dlc, demo, software, music, mod, video, series, hardware, or all. Default game

### `steam_categories`

- **HTTP:** `GET /steam/categories`
- **What:** List the Steam store categories. Lists every category Steam puts on a store page, with its id, name and icon: item types, player modes, features, accessibility options, controller support and cloud gaming. The ids go in the categories filter of /steam/catalog and are the category ids of /steam/app.
- **Params:** `l` (string, optional) — Steam language name for the names. Default english

### `steam_category`

- **HTTP:** `GET /steam/category/{slug}`
- **What:** Browse a store category (tag) with weighted community tags. Returns a catalog slice for a community tag / category, carrying each item's WEIGHTED community tags, review-score breakdown, developer/publisher credits, release date, platforms and price. The slug is a numeric tag id or a tag name (case- and separator-insensitive, e.g. rogue_like); resolve ids via /steam/tags/list. Ordering is Steam's default relevance — for sorted or os/price-faceted browse use /steam/tags.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `coming_soon_only` (boolean, optional) — Only unreleased / coming-soon titles; `count` (integer, optional) — Results per page (max 100); `free` (boolean, optional) — Only free titles; `l` (string, optional) — Steam store language name; `released_only` (boolean, optional) — Only already-released titles; `slug` (string, **required**) — Community tag id (numeric) or tag name slug; `start` (integer, optional) — Result offset for pagination

### `steam_changes`

- **HTTP:** `GET /steam/changes`
- **What:** List the latest changes to Steam apps and packages. Returns the Steam apps and packages whose record changed after a change number, newest first. Without since it returns the last 500 change numbers. Pass the response's change_number as since in the next call to follow changes without gaps. apps_complete and packages_complete are false when since is too old for Steam to list everything.
- **Params:** `since` (integer, optional) — Change number; only later changes are returned. Pass the last response's change_number to continue. Default 500 numbers before the newest. Steam lists apps for about the last 5000 numbers and packages for somewhat longer

### `steam_charts_best_of_year`

- **HTTP:** `GET /steam/charts/best-of-year`
- **What:** List Steam's Best of Steam year pages. Returns the Best of Steam year pages Steam publishes (name, store url_path, start date and the banner image paths), newest first. Use /steam/charts/yearly-top-releases for a year's top releases.
- **Params:** _none_

### `steam_charts_concurrent`

- **HTTP:** `GET /steam/charts/concurrent`
- **What:** Get Steam's live games-by-concurrent-players leaderboard. Returns the live leaderboard of games ranked by current concurrent players (rank, appid, current concurrent, peak). By default each row is enriched with the game name and review summary; pass enrich=false for raw ranked app ids.
- **Params:** `cc` (string, optional) — Store country code (ISO) for name enrichment; `enrich` (boolean, optional) — Attach game name and review summary to each rank; `l` (string, optional) — Steam store language name for name enrichment

### `steam_charts_monthly_top_releases`

- **HTTP:** `GET /steam/charts/monthly-top-releases`
- **What:** Get one month's top 50 Steam releases by revenue. Returns Steam's "Top 50 products released this month, by revenue" chart for one month, grouped into gold (12), silver (12) and bronze (26) tiers. Steam sorts each tier randomly, so the tier is not a rank order and no position within a tier is implied; rows are ordered by tier, release date, then app id. month defaults to the last complete month in UTC; the current, unfinished month returns an empty list. By default each release is enriched with the game name and review summary; pass enrich=false for app ids only. For the index of months Steam publishes, use /steam/charts/top-releases.
- **Params:** `cc` (string, optional) — Store country code (ISO) for name enrichment; `enrich` (boolean, optional) — Attach game name and review summary to each release; `include_dlc` (boolean, optional) — Also return Steam's DLC releases chart as dlc_releases; `l` (string, optional) — Steam store language name for name enrichment; `limit` (integer, optional) — Products to ask Steam for, 100-1000; omit for Steam's default chart of 50; `month` (string, optional) — Release month as YYYY-MM, from 2020-01 up to the current month; default is the last complete month (UTC)

### `steam_charts_most_played`

- **HTTP:** `GET /steam/charts/most-played`
- **What:** Get Steam's weekly most-played games chart. Returns Steam's weekly most-played chart: the top games ranked by peak concurrent players over the last week (rank, appid, previous-week rank, peak players). By default each row is enriched with the game name and review summary; pass enrich=false for the raw ranked app ids only.
- **Params:** `cc` (string, optional) — Store country code (ISO) for name enrichment; `enrich` (boolean, optional) — Attach game name and review summary to each rank; `l` (string, optional) — Steam store language name for name enrichment

### `steam_charts_steam_deck`

- **HTTP:** `GET /steam/charts/steam-deck`
- **What:** Get Steam's top played games on Steam Deck. Returns Steam's "Top played on Steam Deck" chart: up to 100 games ranked by play on Steam Deck over the past week, month or year (Steam refreshes each window daily), with each game's rank in the previous window. By default each rank is enriched with the game name and review summary; pass enrich=false for app ids only.
- **Params:** `cc` (string, optional) — Store country code (ISO) for name enrichment; `count` (integer, optional) — Number of ranks, 1-100; `enrich` (boolean, optional) — Attach game name and review summary to each rank; `l` (string, optional) — Steam store language name for name enrichment; `period` (string, optional) — Time window the chart covers

### `steam_charts_top_releases`

- **HTTP:** `GET /steam/charts/top-releases`
- **What:** Get Steam's monthly best-new-releases index. Returns Steam's monthly top-releases index: one page per month, each listing that month's top-released app ids (with the month label and start date). The app-id lists are large and not name-enriched; resolve names via /steam/items.
- **Params:** _none_

### `steam_charts_yearly_top_releases`

- **HTTP:** `GET /steam/charts/yearly-top-releases`
- **What:** Get one year's top Steam releases. Returns Steam's yearly top-releases chart for one year: the combined app and DLC releases list in Steam's bands (tier_rank), and Steam's top_app_list of 600 apps with their band and type code. Steam does not label the bands or the type codes and sorts rows within a band arbitrarily, so no ranking inside a band is implied. year defaults to the last complete year (UTC); the current, unfinished year returns empty lists. include_dlc=true adds the DLC chart. Releases are enriched with the game name and review summary unless enrich=false. For one month's chart use /steam/charts/monthly-top-releases.
- **Params:** `cc` (string, optional) — Store country code (ISO) for name enrichment; `enrich` (boolean, optional) — Attach game name and review summary to each release; `include_dlc` (boolean, optional) — Also return Steam's DLC releases chart as dlc_releases; `l` (string, optional) — Steam store language name for name enrichment; `year` (string, optional) — Release year as YYYY, from 2020 up to the current year; default is the last complete year (UTC)

### `steam_community_recommendations`

- **HTTP:** `GET /steam/community-recommendations`
- **What:** Get the store's community-recommended reviews feed. Returns a batch of recent, quality user reviews recommended across the whole store (author, playtime, helpful votes, and the recommended app). Filter by review kind/sort, reviewer playtime window, review language, and store region. The endpoint serves a fixed batch and does not support tag filtering or deep pagination.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code; `playtime_max` (integer, optional) — Maximum reviewer playtime in hours (0 = no maximum); `playtime_min` (integer, optional) — Minimum reviewer playtime in hours (0 = no minimum); `review_filter` (string, optional) — Review kind / sort; `review_language` (string, optional) — Review language: 'my_languages' or a Steam language name

### `steam_creator_media`

- **HTTP:** `GET /steam/creators/{profile}/media`
- **What:** Browse a public Steam creator's media. Lists the current public Screenshots, Artwork, or Videos page on a Steam profile, with the source's item ids, titles and media links.
- **Params:** `appid` (string, optional) — Steam app id filter; `layout` (string, optional) — Source media layout from creator media discovery; videos have only imagewall; `page` (integer, optional) — Upstream profile page; `profile` (string, **required**) — Steam vanity profile name or numeric 17-digit SteamID; `sort` (string, optional) — Source media sort value from creator media discovery; `type` (string, **required**) — Public media category; `view` (string, optional) — Creator's Items or Favorites view

### `steam_creator_media_discovery`

- **HTTP:** `GET /steam/creators/{profile}/media/discovery`
- **What:** Discover a Steam creator's media filters. Reads one public creator media page and returns available profile tabs, public app filters, Items/Favorited views, sort and layout values.
- **Params:** `profile` (string, **required**) — Steam vanity profile name or numeric 17-digit SteamID; `type` (string, **required**) — Public media page

### `steam_creator_profile`

- **HTTP:** `GET /steam/creators/{profile}`
- **What:** Get a public Steam creator profile. Returns the public profile name, SteamID64, summary, visible real name and location, avatar, and public media/Workshop tab links and counts.
- **Params:** `profile` (string, **required**) — Steam vanity profile name or numeric 17-digit SteamID

### `steam_creator_workshop`

- **HTTP:** `GET /steam/creators/{profile}/workshop`
- **What:** Browse a public creator's Steam Workshop items or collections. Lists one public profile Workshop page. Section, app, tag, Items/Favorited view, pagination and page size mirror the creator's own Workshop tab; use steam_creator_workshop_discovery for available values.
- **Params:** `appid` (string, optional) — Public app id from discovery; 0 is all games; `page` (integer, optional) — Steam source page p; `page_size` (integer, optional) — Steam page size; `profile` (string, **required**) — Steam vanity profile name or numeric 17-digit SteamID; `section` (string, optional) — Creator Workshop section; `tag` (array, optional) — Repeatable source tag name from discovery; `view` (string, optional) — Creator's Items or public Favorites view

### `steam_creator_workshop_discovery`

- **HTTP:** `GET /steam/creators/{profile}/workshop/discovery`
- **What:** Discover a creator's Steam Workshop filters. Reads the selected public profile Workshop tab and returns its available app choices, tag names, views, sort and page-size values.
- **Params:** `appid` (string, optional) — Filter tag choices to one public app; `profile` (string, **required**) — Steam vanity profile name or numeric 17-digit SteamID; `section` (string, optional) — Creator Workshop section

### `steam_curator`

- **HTTP:** `GET /steam/curator`
- **What:** Get a Steam curator profile. Returns one Steam curator's profile: name, description, followers, number of reviews, usual tags, the websites and social profiles it links to, its Steam group and the day that group was founded.
- **Params:** `curator_id` (string, **required**) — Numeric curator id, the number in a store.steampowered.com/curator/ URL, e.g. 1850. Find ids with /steam/curators

### `steam_curator_lists`

- **HTTP:** `GET /steam/curator/lists`
- **What:** List a Steam curator's themed lists. Returns the themed lists one Steam curator made, such as a list of its favorite strategy games. Each list has its title, text, dates and every app in it with the curator's review. A curator without lists returns an empty list.
- **Params:** `count` (integer, optional) — Lists per page, 1-50. Default 10; `curator_id` (string, **required**) — Numeric curator id, e.g. 1850. Find ids with /steam/curators; `start` (integer, optional) — Zero-based offset. Default 0

### `steam_curator_reviews`

- **HTTP:** `GET /steam/curator/reviews`
- **What:** List a Steam curator's reviews. Returns the reviews of one Steam curator with the game, verdict, text, day, link to the full review, whether the product was free, and the game's current price and tags. Order by newest review, best-selling game, newest game or discount, and filter by verdict or community tag. It also counts the curator's reviews by verdict and by tag.
- **Params:** `cc` (string, optional) — Store country code (ISO) that sets the prices. Default us; `count` (integer, optional) — Reviews per page, 1-100. Default 25; `curator_id` (string, **required**) — Numeric curator id, e.g. 1850. Find ids with /steam/curators; `sort` (string, optional) — Order: recent (newest review first), topsellers (best-selling games first), newreleases (newest games first) or discounted (games on sale). Default recent; `start` (integer, optional) — Zero-based offset. Default 0; `tags` (string, optional) — Comma-separated community tag ids; the game must have every one. The response's tag_counts lists the most common; `verdict` (string, optional) — Keep one verdict: all, recommended, not_recommended or informational. Default all

### `steam_curators`

- **HTTP:** `GET /steam/curators`
- **What:** List Steam's top curators. Returns Steam's curator ranking. Each curator has its name, description, followers, number of reviews by verdict, last review time, links and up to eight recent reviews. By default it lists curators who reviewed something in recent months, as Steam does; state=all adds the rest. Steam offers no search by curator name.
- **Params:** `count` (integer, optional) — Curators per page, 10-50. Default 25; `start` (integer, optional) — Zero-based offset. Default 0; `state` (string, optional) — Active lists curators who posted a review in recent months, as Steam's own list does; all includes the rest. Default active

### `steam_discussion_board_topics`

- **HTTP:** `GET /steam/discussions/boards/{forum_id}/topics`
- **What:** Browse topics on a Steam discussion board. Lists one topic page from the public app board using Steam's fp page parameter. Use steam_discussion_boards to discover the board id and steam_discussion_thread to read a topic and its paged replies. The response's search_id searches this board with steam_discussion_search.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `forum_id` (string, **required**) — Board path id from steam_discussion_boards; `page` (integer, optional) — Upstream forum page fp

### `steam_discussion_boards`

- **HTTP:** `GET /steam/discussions/boards`
- **What:** Discover Steam discussion boards. Lists the public discussion boards displayed for one app and returns each board's upstream thread path id and search id.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_discussion_search`

- **HTTP:** `GET /steam/discussions/search`
- **What:** Search Steam discussions. Searches one app discussion board using Steam's q, gidforum and p inputs. Each board has its own search id: read search_id from steam_discussion_board_topics (steam_discussion_boards returns it for board 0), and use steam_discussion_thread to open a result.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `page` (integer, optional) — Upstream result page; `search_id` (string, **required**) — search_id of one board, from steam_discussion_board_topics (or steam_discussion_boards for board 0); `term` (string, **required**) — Search text

### `steam_discussion_thread`

- **HTTP:** `GET /steam/discussions/threads/{id}`
- **What:** Get a Steam discussion thread. Returns one public app discussion thread page with the original post, replies, public author names and profile links. Use the thread id and forum id from steam_discussion_search.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `forum_id` (string, **required**) — Thread-path forum id; `id` (string, **required**) — Numeric Steam discussion thread id; `page` (integer, optional) — Steam reply page ctp

### `steam_featured`

- **HTTP:** `GET /steam/featured`
- **What:** Get the Steam store featured capsules. Returns the storefront's featured capsules for a region (per-platform featured lists plus large spotlight capsules), including discount and price fields.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code

### `steam_featured_categories`

- **HTTP:** `GET /steam/featured-categories`
- **What:** Get Steam top sellers, new releases, specials and coming soon. Returns the storefront merchandising buckets for a region: specials, top_sellers, new_releases, and coming_soon, each with its item list.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code

### `steam_guide`

- **HTTP:** `GET /steam/guides/{id}`
- **What:** Get a public Steam Community Guide. Returns a public web guide's title, author, rendered description, sections, tags, and page metadata from its Steam Community page.
- **Params:** `id` (string, **required**) — Numeric Steam published guide id

### `steam_guide_comments`

- **HTTP:** `GET /steam/guides/{id}/comments`
- **What:** List public comments on a Steam Community Guide. Returns one read-only page of public comments for a guide. Steam's public comment route requires both the guide owner SteamID and published guide id; the guide detail response supplies the owner_id.
- **Params:** `count` (integer, optional) — Comments per page (maximum 100); `id` (string, **required**) — Numeric Steam published guide id; `owner_id` (string, **required**) — Numeric SteamID of the guide owner; `start` (integer, optional) — Comment offset

### `steam_guides`

- **HTTP:** `GET /steam/guides`
- **What:** Browse public Steam Community Guides. Browses or searches one app's public Steam Guides page. An optional term is sent to Steam's searchText filter; sort, language, category, tag, page size, and pagination follow the public page.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `category` (array, optional) — Steam Guides category labels; repeat to select multiple; `language` (string, optional) — Steam Guides language value; `locale` (string, optional) — Steam Community interface locale; does not filter guide language; `page` (integer, optional) — Upstream page number; `page_size` (integer, optional) — Steam page-size option; the home sort may ignore it; `sort` (string, optional) — Steam browse sort; `tag` (array, optional) — App-specific guide tags or topics; repeat to select multiple, values discovered from /steam/guides/discovery; `term` (string, optional) — Optional search text passed to Steam's searchText filter

### `steam_guides_author`

- **HTTP:** `GET /steam/guides/authors/{profile}`
- **What:** Browse public guides on a Steam profile. Lists the public Guides tab for a numeric SteamID or vanity profile. view=items lists guides published by the profile; view=favorited lists public guides it favorited. Discovery provides the profile's public game filters.
- **Params:** `appid` (string, optional) — Game app id from /steam/guides/authors/{profile}/discovery; 0 selects all games; `locale` (string, optional) — Steam Community interface locale; does not filter guides; `page` (integer, optional) — Upstream page number; `page_size` (integer, optional) — Steam page-size choice; `profile` (string, **required**) — Numeric SteamID or vanity profile name; `view` (string, optional) — Profile guide list

### `steam_guides_author_discovery`

- **HTTP:** `GET /steam/guides/authors/{profile}/discovery`
- **What:** Discover profile Guides views and game filters. Returns the public Items/Favorited views, app IDs and game names, Steam Community interface locale choices, and page-size values displayed on one Steam profile's Guides tab.
- **Params:** `profile` (string, **required**) — Numeric SteamID or vanity profile name

### `steam_guides_discovery`

- **HTTP:** `GET /steam/guides/discovery`
- **What:** Discover Steam Community Guides filters. Returns the live per-app Guides categories, languages, app-specific tags, and browse sorts from the Steam Guides filter form.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_guides_featured`

- **HTTP:** `GET /steam/guides/featured`
- **What:** List featured Steam Community Guides. Returns Steam's curated example guides and the total guide count displayed on the global Guides landing page.
- **Params:** _none_

### `steam_hardware_survey`

- **HTTP:** `GET /steam/hardware-survey`
- **What:** Get the Steam Hardware & Software Survey. Returns the latest month of Steam's Hardware & Software Survey: operating system, RAM, CPU, GPU, VRAM, display resolution, language, storage and VR headset shares, each line with its percentage of surveyed users and its month-over-month change in percentage points. Filter by platform (combined, windows, mac, linux) and optionally return one section. Steam publishes only the current month on this page; the month is reported in month.
- **Params:** `platform` (string, optional) — Platform filter; `section` (string, optional) — Return only one section

### `steam_items`

- **HTTP:** `GET /steam/items`
- **What:** Resolve a batch of app ids to store items with weighted tags. Resolves up to 100 Steam app ids in one call to store items, each carrying its WEIGHTED community tags, review-score breakdown, developer/publisher credits, release date, platforms and price. The batch enrichment primitive for the community-tag taxonomy.
- **Params:** `appids` (string, **required**) — Comma-separated numeric app ids (max 100); `cc` (string, optional) — Store country code (ISO, selects currency); `include` (string, optional) — Optional comma-separated blocks to add to each item, returned in its extras: assets, screenshots, trailers, ratings, full_description, supported_languages, links, included_items, assets_without_overrides, or all (default none); `l` (string, optional) — Steam store language name

### `steam_market_listing`

- **HTTP:** `GET /steam/market/listing`
- **What:** Get a Steam Community Market item group. Reads Steam's market listing page for one item group: every variant (wear, StatTrak, Souvenir) with its lowest price, one page of live listings with each asset's float value, pattern seed and inspect link, the order book for the selected variant, and the daily sales history. Prices are integers in the minor units of the currency Steam chose from the request's region, reported in currency.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `bucket` (string, optional) — Exact market hash name from buckets[] whose order book to return; `name` (string, **required**) — Item group id from a market listing URL, or an exact market hash name; `start` (integer, optional) — Zero-based offset into the listings

### `steam_market_price`

- **HTTP:** `GET /steam/market/price`
- **What:** Get a Steam Community Market price overview. Returns the lowest listed price, the median recent sale price and the 24-hour sales volume Steam's market shows for one item, in the chosen Steam currency. The item is the exact market hash name (for a skin, with its wear suffix).
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `currency` (integer, optional) — Steam currency id: 1 USD, 2 GBP, 3 EUR, 4 CHF, 5 RUB, 6 PLN, 7 BRL, 8 JPY, 9 NOK, 10 IDR, 11 MYR, 12 PHP, 13 SGD, 14 THB, 15 VND, 16 KRW, 17 TRY, 18 UAH, 19 MXN, 20 CAD, 21 AUD, 22 NZD, 23 CNY, 24 INR, 25 CLP, 26 PEN, 27 COP, 28 ZAR, 29 HKD, 30 TWD, 31 SAR, 32 AED, 34 ARS, 35 ILS, 37 KZT, 38 KWD, 39 QAR, 40 CRC, 41 UYU; `market_hash_name` (string, **required**) — Exact market hash name

### `steam_market_search`

- **HTTP:** `GET /steam/market/search`
- **What:** Search the Steam Community Market. Searches the Steam Community Market and returns one page of item groups with their sell listing counts, buy order counts and lowest price (formatted in the currency Steam chooses from the request's region), plus, when appid is given, the filter facets with their values. Filter with filters=Facet:value taken from those facets, sort with sort, and page with start and count. Use group_id with /steam/market/listing for the listings and order book, and market_hash_name with /steam/market/price for a price overview.
- **Params:** `appid` (string, optional) — Numeric Steam app id to search inside; `count` (integer, optional) — Results per page, 1-100; `filters` (string, optional) — Comma-separated Facet:value filters from the facets list; needs appid; `q` (string, optional) — Search text matched against item names; `sort` (string, optional) — Result order; `start` (integer, optional) — Zero-based offset of the first result

### `steam_news`

- **HTTP:** `GET /steam/news`
- **What:** Get recent news posts for a Steam app. Returns recent news and announcement posts for a Steam app by numeric `appid` (for example `570`). `count` sets the number of posts (default 10, max 50) and `maxlength` caps each post body in characters (default 300, `-1` for the full body). Each post has `gid`, title, URL, author, contents, feed label and name, `date`, `is_external_url` and `tags`.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `count` (integer, optional) — Number of posts (max 50); `maxlength` (integer, optional) — Max characters of each post body; default 300, set -1 for full content

### `steam_package`

- **HTTP:** `GET /steam/package`
- **What:** Get Steam store details for a package. Returns details for a Steam package (a purchasable bundle): name, the apps it contains, price, platforms, and release date. cc selects the store region and price currency.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code; `packageid` (string, **required**) — Numeric Steam package id

### `steam_package_contents`

- **HTTP:** `GET /steam/package/contents`
- **What:** List the apps and depots a Steam package grants. Returns every app and depot one Steam package (sub) grants, with its billing type, license type, status and sale rules. It covers free, promotional and retired packages the store no longer describes. For the price of a package on sale, use /steam/package.
- **Params:** `packageid` (string, **required**) — Numeric Steam package (sub) id, e.g. 54029

### `steam_players`

- **HTTP:** `GET /steam/players`
- **What:** Get the current concurrent-player count for a Steam app. Returns the current number of concurrent players for a Steam app, given its numeric `appid` such as `570`. The response has `appid`, `player_count` and a `source_url`. An app with no player-count data returns 404.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_points_shop_apps`

- **HTTP:** `GET /steam/points-shop/apps`
- **What:** List games with Steam Points Shop items. Lists every game and Steam event that has Points Shop items, with whether anyone can buy some of them or only owners of the game. Filter to events or to entries open to everyone.
- **Params:** `count` (integer, optional) — Entries per page, 1-5000. Default 1000; `events_only` (boolean, optional) — Keep only Steam events, such as seasonal sales. Default false; `open_only` (boolean, optional) — Keep only entries with items anyone can buy, without owning the game. Default false; `start` (integer, optional) — Zero-based offset. Default 0

### `steam_points_shop_items`

- **HTTP:** `GET /steam/points-shop/items`
- **What:** List Steam Points Shop items. Lists the rewards of the Steam Points Shop: backgrounds, emoticons, stickers, chat effects, avatar frames, animated avatars, profiles, keyboard skins, startup movies, badges and bundles. Each has its price in points, game, dates, pictures and videos. Filter by game, kind, animation, name or community tag, and page with cursor.
- **Params:** `appids` (string, optional) — Comma-separated appids; keeps the items of those games. Default every game. Find games with /steam/points-shop/apps; `count` (integer, optional) — Items per page, 1-100. Default 25; `cursor` (string, optional) — Next_cursor of the previous page. Keep the other parameters the same; `filter` (string, optional) — Filter: any, animated, still, profile_bundle (profiles sold as a set) or tiled (backgrounds that repeat). Default any; `include_unavailable` (boolean, optional) — Also list items that cannot be bought on their own, such as those sold only in a set. Default false; `l` (string, optional) — Steam language name for item names. Default english; `search` (string, optional) — Words to find in item names; `sort` (string, optional) — Order: newest or popular. Default newest; `tags` (string, optional) — Comma-separated community tag ids; the item's game must have every one. Find ids with /steam/tags/list; `type` (string, optional) — Kind of item: background, emoticon, sticker, chat_effect, mini_profile_background, avatar_frame, animated_avatar, profile, keyboard_skin, startup_movie, badge or bundle. Default every kind

### `steam_promotions`

- **HTTP:** `GET /steam/promotions`
- **What:** List the messages Steam promotes now. Returns the messages Steam shows everyone in the pop-up of its client right now: seasonal sales, weekend and midweek deals, free weekends, new releases and pre-purchases. Each has its kind, start and end, the app, package, publisher or bundle it is about, its link and its content. There are often only a few, and past messages are not available.
- **Params:** `cc` (string, optional) — Store country code (ISO); some messages are shown in chosen countries only. Default us

### `steam_reviews`

- **HTTP:** `GET /steam/reviews`
- **What:** List reviews for a Steam app. Returns a page of user reviews for an app with cursor pagination and an aggregate query_summary (score, positive/negative totals). Aggregate totals populate only on the first page (cursor=*). Pass the returned cursor back to page.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `cursor` (string, optional) — Pagination cursor from the previous page; `day_range` (integer, optional) — Look-back window in days (filter=all only, max 365); `filter` (string, optional) — Sort order; `language` (string, optional) — Steam language name or 'all'; `num_per_page` (integer, optional) — Reviews per page (max 100); `purchase_type` (string, optional) — Purchase source filter; `review_type` (string, optional) — Review sentiment filter

### `steam_reviews_histogram`

- **HTTP:** `GET /steam/reviews/histogram`
- **What:** Get the review up/down histogram for a Steam app. Returns the positive/negative recommendation counts over time (the store review graph): weekly/monthly rollups plus recent daily buckets.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `language` (string, optional) — Steam language name or 'all'

### `steam_search`

- **HTTP:** `GET /steam/search`
- **What:** Search the Steam store by title. Resolves a search term to Steam apps via the store typeahead (title, appid, price, platforms, metascore). Best for title -> appid lookup; returns roughly ten results. For faceted, paginated search use /steam/search/results.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code; `term` (string, **required**) — Search term

### `steam_search_filters`

- **HTTP:** `GET /steam/search/filters`
- **What:** List every Steam store search filter value. Lists every filter of Steam's store search with all of its values and labels: tags, item types, features, player modes, controller support, accessibility, platforms, languages, Deck compatibility, VR, price steps and sort orders. Filters are named like the parameters of /steam/tags, so a value can be sent there as it is. Read live from Steam's search page.
- **Params:** `cc` (string, optional) — Store country code (ISO) for the price steps; `l` (string, optional) — Steam language name for the labels

### `steam_search_results`

- **HTTP:** `GET /steam/search/results`
- **What:** Faceted, paginated Steam store search. Runs the Steam store search with pagination and sorting and returns the result rows (appid, title, release date, review summary, price, platforms). Supports start/count paging and sort_by.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `count` (integer, optional) — Results per page (max 100); `l` (string, optional) — Language code; `sort_by` (string, optional) — Sort order; `start` (integer, optional) — Result offset for pagination; `term` (string, **required**) — Search term

### `steam_stats_bandwidth`

- **HTTP:** `GET /steam/stats/bandwidth`
- **What:** Get the bandwidth of Steam downloads over 48 hours. Returns the bandwidth Steam's download servers used over the last 48 hours, in gigabits per second every ten minutes, for each of eight world regions, with the current value and the peak.
- **Params:** _none_

### `steam_stats_downloads`

- **HTTP:** `GET /steam/stats/downloads`
- **What:** Get Steam download traffic by country. Returns how many bytes Steam delivered to each country in the last 7 days and the average download speed there, plus the same for each US state. These are the numbers behind the map on Steam's download statistics page.
- **Params:** _none_

### `steam_stats_downloads_networks`

- **HTTP:** `GET /steam/stats/downloads/networks`
- **What:** Get Steam download speeds of a country's networks. Returns the largest internet providers of one country by Steam traffic, up to ten, with the average download speed of Steam clients on each.
- **Params:** `country` (string, **required**) — Three-letter ISO country code, e.g. USA, DEU or JPN. /steam/stats/downloads lists the codes

### `steam_stats_users`

- **HTTP:** `GET /steam/stats/users`
- **What:** Get how many users are logged in to Steam. Returns how many accounts are logged in to Steam now and at each sample of the last 48 hours, about one every five minutes. It is the series behind the chart on Steam's own stats page and covers all of Steam; for one game use /steam/players.
- **Params:** _none_

### `steam_steamspy`

- **HTTP:** `GET /steam/steamspy`
- **What:** Get SteamSpy third-party ownership and playtime estimates. Returns third-party ownership, concurrent-user, playtime, and review estimates for an app from SteamSpy. These are SteamSpy estimates, not official Steam figures.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_tags`

- **HTTP:** `GET /steam/tags`
- **What:** Browse the Steam store by community tag and store facets. Browses the store by the community-tag taxonomy (Roguelike, Metroidvania, Cozy...) and the store filter facets, with no free-text term. Filter by one or more tag ids, a store category id, platform (os), a maximum price, specials-only, and hide-free-to-play; sort and page the browse-rank rows. Each row includes its community tag ids (resolve names via /steam/tags/list). Pagination runs the full result set (total is the real, fully-pageable match count); paging past total returns an empty page.
- **Params:** `accessibility` (string, optional) — Comma-separated accessibility filter ids (e.g. 65 subtitle options); list them via /steam/search/filters; `category1` (string, optional) — Comma-separated item type ids, any may match (e.g. 998 games, 21 DLC); list them via /steam/search/filters; `category2` (string, optional) — Comma-separated feature ids (e.g. 22 Steam Achievements, 29 Steam Trading Cards); `category3` (string, optional) — Comma-separated player mode ids (e.g. 2 single-player, 9 co-op); `cc` (string, optional) — Store country code (ISO, selects currency); `controllersupport` (string, optional) — Comma-separated controller filter ids (e.g. 28 full support, 60 gamepad preferred); list them via /steam/search/filters; `count` (integer, optional) — Results per page (max 100); `deck_compatibility` (string, optional) — Comma-separated Steam Deck ratings: 2 playable, 3 verified; `developer` (string, optional) — Exact developer name as the store spells it, case included; `filter` (string, optional) — Curated preset applied within the other facets; `franchise` (string, optional) — Exact franchise name as the store spells it, case included; `hidef2p` (boolean, optional) — Hide free-to-play titles; `l` (string, optional) — Language code; `maxprice` (string, optional) — Maximum price as whole cents in the cc currency, or the literal 'free'; `os` (string, optional) — Comma-separated platform filter subset of: win, mac, linux; `publisher` (string, optional) — Exact publisher name as the store spells it, case included; `sort_by` (string, optional) — Sort order; `specials` (boolean, optional) — Only discounted titles; `start` (integer, optional) — Result offset for pagination; `supportedlang` (string, optional) — Only titles supporting this Steam language name; `tags` (string, optional) — Comma-separated numeric community tag ids (all must match); resolve ids via /steam/tags/list; `untags` (string, optional) — Comma-separated numeric community tag ids to EXCLUDE; `unvrsupport` (string, optional) — Comma-separated VR filter ids to EXCLUDE: 401 VR only, 402 VR supported; `vrsupport` (string, optional) — Comma-separated VR filter ids: 401 VR only, 402 VR supported

### `steam_tags_list`

- **HTTP:** `GET /steam/tags/list`
- **What:** List Steam community tag ids and names. Returns Steam's popular community tags (numeric id + localized name) so callers can map a tag name to the id that /steam/tags and /steam/category expect.
- **Params:** `l` (string, optional) — Steam store language name for the tag labels

### `steam_top_sellers`

- **HTTP:** `GET /steam/top-sellers`
- **What:** Get Steam's weekly top-sellers chart for a country. Returns the store's weekly top-sellers chart for a country or worldwide, each rank carrying the full store item (name, price, weighted community tags, review summary, platforms). cc selects the country whose sales ranking and currency are returned; cc=global returns the worldwide chart (Steam's /charts/topselling/global) priced in USD.
- **Params:** `cc` (string, optional) — Country code (ISO) whose weekly sales ranking is returned, or global for the worldwide chart; `count` (integer, optional) — Page size, 1-100 (Steam page_count); omit for Steam's default page of 20 ranks; `l` (string, optional) — Steam store language name; `start` (integer, optional) — Zero-based rank offset of the page (Steam page_start); the next_page_start value in extras is the following page; `start_date` (integer, optional) — Unix seconds inside the weekly chart you want; Steam snaps it to that chart week and returns the latest week for a future value

### `steam_top_sellers_countries`

- **HTTP:** `GET /steam/top-sellers/countries`
- **What:** List the countries Steam publishes a top-sellers chart for. Returns the countries Steam publishes a weekly top-sellers chart for (country code and name): the value space of the cc parameter of /steam/top-sellers. The worldwide chart is requested with cc=global and is not in this list.
- **Params:** _none_

### `steam_workshop`

- **HTTP:** `GET /steam/workshop`
- **What:** Browse Steam Workshop items or collections. Lists the current public result page Steam serves for one app and source section. Section-specific sort choices, public special filters and app-specific tag values come from steam_workshop_discovery. For sort=trend, days accepts 7, 30, 90, 180 or 365. Result rows preserve Steam's item fields.
- **Params:** `appid` (string, **required**) — Numeric Steam app id; `days` (integer, optional) — Trend window for sort=trend; `page` (integer, optional) — Upstream page number; `page_size` (integer, optional) — Steam page size; `section` (string, optional) — Public Workshop section returned by discovery; `sort` (string, optional) — Steam browse sort returned for the selected section by discovery; `special_filter` (integer, optional) — Source filter listed for the selected section and sort by steam_workshop_discovery; `tag` (array, optional) — Repeatable upstream tag value from steam_workshop_discovery; `term` (string, optional) — Optional upstream search text

### `steam_workshop_comments`

- **HTTP:** `GET /steam/workshop/items/{id}/comments`
- **What:** List Steam Workshop comments. Returns one public Steam Workshop comment page with author names, profile links, timestamps and text. Provide the item id and its owner SteamID from steam_workshop_item.
- **Params:** `count` (integer, optional) — Upstream page size, capped at 100; `id` (string, **required**) — Numeric Workshop published-file id; `owner_id` (string, **required**) — Numeric item owner SteamID from steam_workshop_item; `start` (integer, optional) — Upstream comment offset

### `steam_workshop_discovery`

- **HTTP:** `GET /steam/workshop/discovery`
- **What:** Discover Steam Workshop sections and tags. Reads the app's public Workshop page and returns its declared per-resource tag groups. Use those exact values with steam_workshop.
- **Params:** `appid` (string, **required**) — Numeric Steam app id

### `steam_workshop_item`

- **HTTP:** `GET /steam/workshop/items/{id}`
- **What:** Get a Steam Workshop item or collection. Returns the public Workshop item's title, owner, description, tags, preview images and, for a collection, all child items displayed by Steam.
- **Params:** `id` (string, **required**) — Numeric Steam published-file id

## PlayStation (10)

### `playstation_browse`

- **HTTP:** `GET /playstation/browse`
- **What:** Browse the PlayStation Store all-games grid. Returns a page of the PlayStation Store "all games" grid with per-item price, platforms, and media, plus the available filter facets (price, genre, platform, subscription, content type, etc.) with value counts. Pass page to advance; next_page is set when more results exist. Pass filter (repeatable facet:key values taken from the returned facets) and sort to narrow and order the grid. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `filter` (array, optional) — Repeatable facet:key filter taken from the grid facets, for example conceptGenres:ACTION or targetPlatforms:PS5. Values of one facet are OR-ed, different facets are AND-ed. Facet names: ageRating, conceptCompatibilityNotices, conceptGenres, conceptReleaseDate, productGenres, productReleaseDate, productVrCompatibility, storeDisplayClassification, targetPlatforms, webBasePrice; `l` (string, optional) — Language code; `page` (integer, optional) — 1-based page number; `sort` (string, optional) — Sort order; omit for the store default

### `playstation_category`

- **HTTP:** `GET /playstation/category`
- **What:** Browse a PlayStation Store category grid. Returns a page of a specific PlayStation Store category grid (by category UUID) with per-item price, platforms, and media, plus the available filter facets with value counts. Pass page to advance; next_page is set when more results exist. Pass filter (repeatable facet:key values taken from the returned facets) and sort to narrow and order the grid. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `filter` (array, optional) — Repeatable facet:key filter taken from the grid facets, for example conceptGenres:ACTION or targetPlatforms:PS5. Values of one facet are OR-ed, different facets are AND-ed. Facet names: ageRating, conceptCompatibilityNotices, conceptGenres, conceptReleaseDate, productGenres, productReleaseDate, productVrCompatibility, storeDisplayClassification, targetPlatforms, webBasePrice; `id` (string, **required**) — Category UUID; `l` (string, optional) — Language code; `page` (integer, optional) — 1-based page number; `sort` (string, optional) — Sort order; omit for the store default

### `playstation_concept`

- **HTTP:** `GET /playstation/concept`
- **What:** Get PlayStation Store details for a concept (game hub). Returns store metadata for a PlayStation concept: title, publisher, release date, platforms, genres, description, content rating, aggregate star rating, the default product's purchase price, media, and the full lists of purchasable editions and add-ons. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `id` (string, **required**) — Numeric PlayStation concept id; `l` (string, optional) — Language code

### `playstation_concept_reviews`

- **HTTP:** `GET /playstation/concept/reviews`
- **What:** Get PlayStation concept reviews. Returns one page of written PlayStation Store reviews for a concept (game hub), each with its title, body, rating, helpful count, spoiler flag, the edition the reviewer owned, and reviewer identity (online id, PS Plus subscriber status, verified-purchase status, avatar). Also includes the concept's aggregate star rating (including its rating distribution). page/page_size page through the full review list (total_count reports the true upstream review count, has_next_page whether a later page has more), sort controls ordering, and rating optionally filters to one star value. Reviews are region-scoped: cc selects the store region whose reviews are returned (and the price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO); `id` (string, **required**) — Numeric PlayStation concept id; `l` (string, optional) — Language code; `page` (integer, optional) — 1-based page number; `page_size` (integer, optional) — Reviews per page; `rating` (integer, optional) — Filter to one star rating (1-5); `sort` (string, optional) — Sort order

### `playstation_deals`

- **HTTP:** `GET /playstation/deals`
- **What:** Get PlayStation Store deals shelves. Returns the PlayStation Store deals landing page as a list of merchandising shelves (sections), each with its titles and per-item price, plus a flattened, de-duplicated item list across all shelves. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code

### `playstation_latest`

- **HTTP:** `GET /playstation/latest`
- **What:** Get PlayStation Store latest-release shelves. Returns the PlayStation Store latest-releases landing page as a list of merchandising shelves (sections), each with its titles and per-item price, plus a flattened, de-duplicated item list across all shelves. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code

### `playstation_page`

- **HTTP:** `GET /playstation/page`
- **What:** Get a PlayStation Store merchandising page by alias. Reads any PlayStation Store merchandising page by alias (e.g. collections, subscriptions, or a promotional alias) and returns its shelves (sections) plus the curated collection links found on the page. Each collection link carries a category_id (UUID) you can pass to /playstation/category to fetch that collection's full, paginated title grid. Known aliases: collections, subscriptions, deals, latest. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `alias` (string, **required**) — Merchandising page alias; `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code

### `playstation_product`

- **HTTP:** `GET /playstation/product`
- **What:** Get PlayStation Store details for a single product. Returns store metadata for a single PlayStation product/edition: title, np title id, parent concept id, product type and store classification, edition name, publisher, release date, platforms, genres, spoken/screen languages, content rating, aggregate star rating, purchase price, and media. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `id` (string, **required**) — PlayStation product id; `l` (string, optional) — Language code

### `playstation_search`

- **HTTP:** `GET /playstation/search`
- **What:** Search the PlayStation Store. Returns a page of PlayStation Store search results (concepts and products) for a term, with pagination and per-item price, platforms, classification, and media. Pass page to advance; next_page is set when more results exist. cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code; `page` (integer, optional) — 1-based page number; `page_size` (integer, optional) — Results per page (max 48); `term` (string, **required**) — Search term

### `playstation_suggest`

- **HTTP:** `GET /playstation/suggest`
- **What:** Get PlayStation Store search suggestions for a term. Returns typeahead-style PlayStation Store search suggestions for a partial or full term: id, name, classification, platforms, publisher, release date, price, a representative image, and a direct store URL per match. Matching is upstream-ordered and loose (it may include titles that only loosely relate to the term), not a ranked exact-substring search. limit caps how many suggestions are returned (max 20; the upstream API does not honor a higher value). cc selects the store region (and price currency); l accepts a language code or locale such as en or en-US, with the locale's primary language used for text.
- **Params:** `cc` (string, optional) — Store country code (ISO, selects currency); `l` (string, optional) — Language code; `limit` (integer, optional) — Maximum number of suggestions to return (max 20); `term` (string, **required**) — Search term (partial or full)

## Roblox (4)

### `roblox_badges`

- **HTTP:** `GET /roblox/badges`
- **What:** List Roblox experience badges. Returns one cursor-paginated page of public badge metadata for a Roblox experience. Pass next_cursor back unchanged as cursor. No user-awarded badge data is returned.
- **Params:** `cursor` (string, optional) — Opaque cursor returned by a previous response; `universe_id` (integer, **required**) — Positive Roblox universe id

### `roblox_game`

- **HTTP:** `GET /roblox/game`
- **What:** Get a Roblox experience. Returns public catalog detail for one Roblox experience, including aggregate votes and its public icon. This endpoint does not return player, account, purchase, or server data.
- **Params:** `universe_id` (integer, **required**) — Positive Roblox universe id

### `roblox_rankings`

- **HTTP:** `GET /roblox/rankings`
- **What:** List Roblox game rankings. Returns one Roblox game ranking shelf, chosen by `sort_id`: `top-trending` (default), `up-and-coming`, `top-playing-now`, `fun-with-friends` or `top-revisited`. Each experience has its name, creator, genre, player count, up and down votes, maturity label, minimum age and URL. Shelves are global, not personalised.
- **Params:** `sort_id` (string, optional) — Ranking shelf: top-trending, up-and-coming, top-playing-now, fun-with-friends, top-revisited

### `roblox_search`

- **HTTP:** `GET /roblox/search`
- **What:** Search Roblox experiences. Searches Roblox experiences for `q` (1 to 256 characters). Each result has its universe and place ids, name, creator, genre, `player_count`, up and down votes, maturity and URL. Pass `next_page` back unchanged as `page_token` for the next page. No account, friend, purchase or inventory data is included.
- **Params:** `page_token` (string, optional) — Opaque page token returned by a previous search; `q` (string, **required**) — Experience search query
