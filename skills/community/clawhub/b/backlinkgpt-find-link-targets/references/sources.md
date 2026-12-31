# Sources in detail

## 1. Pages AI answers cite

Needs AI visibility running (`ai-visibility` skill). `list_ai_visibility_targets` lists pages AI answers cite for prompts that rarely name the brand (named in 10% of answers or fewer over the last 7 days, or the last weekly runs), that don't name the brand themselves, aren't home pages, and are cited by at least 2 such answers on several days or in several weekly runs. Reading it costs nothing.

- **Class first.** `publisher` is the realistic ask. `rival` is a competitor's own roundup: never a normal pitch (an ask-first competitor may trade, see `link-swaps`). `skip`: docs, support, government. Open the homepage before deciding: a site that sells a competing product, or runs its own program for the same buyer, is a rival. Expect most cited gap pages to be rivals' content; a few real publishers a week is normal.
- **Persistence.** Sources churn daily: "best X" citations swap most of their pages from one day to the next. For prompts that run daily, with at least 9 days of history, keep only pages cited on at least 4 of the last 9 days. For weekly prompts count runs: keep pages cited in two of the last four. The target list can be short or empty then, so also read the cited pages directly (`ai-visibility`, section 3). With less history, require 3 or more gap answers or 2 or more engines. A page with a big total and nothing in the last 9 days (weekly prompts: in the last three runs) has gone cold.
- **Rank** by citations on gap prompts, not by all citations, and not by DR: the most-cited lists are often small sites. A page cited 50 times on prompts the brand already wins is worth less than one cited 20 times on a gap prompt.
- **Already listed?** Fetch the page and search it for the brand. A tiny response means a bot wall: mark it unknown, not missing.
- **Own pages first when the theme is empty.** Answers that cite one of the user's own pages name the brand far more often (typically 80 to 100% against 5 to 20%). If no own page is cited for a gap theme, the fix is content on the user's site, not more links: say so.
- **Yield.** Roughly one pitchable page per six unworked pages that pass the persistence test: most drop for having no listed address, being competitor content, or a prior thread.
- Record with `create_prospect`; the target's `status` turns `registered`.
- Never tell the publisher their page is cited by AI in a first message: it raises the price. Citation numbers stay internal (one exception in `replies-and-deals`, price counters).

Without AI visibility, Google's AI Overviews can still be read per search: `create_ai_overview_check` (metered, up to 10 keywords a call, billed only for keywords that show an overview) on the buyer searches of source 3. It starts a check; read it with `get_ai_overview_check` (free) after 2 to 4 minutes. Each keyword returns whether an overview shows, the pages and sites it cites, and whether the user's site is among them. Cited pages that leave the user out are the targets; run the same keywords again on another day before calling a page persistent.

Without either: write 20 to 40 prompts a buyer would ask an assistant ("best <category> for <audience>", "<competitor> alternatives", "how do I <job>"), ask them in the engines you can reach with web search, twice each, and keep the cited URLs per prompt and engine.

## 2. Search Console near page 1

1. `list_search_console_pages` and `list_search_console_queries` (free; the stored last 28 days, queries are site-wide, not per page). Keep non-brand queries in positions 4 to 20 with real impressions (about 200 a month or more). Group them into the 3 or 4 topics that matter.
2. Match each topic to the target page that should rank. A page at position 70 on its head term may need content work. Assess the top 10 only from existing data or after the approvals in step 3. If all results are videos or lists and the indexed page has no impressions, links alone are unlikely to help.
3. Prepare candidate wordings privately. Follow the Search Console privacy rule in `SKILL.md` for both connected data and exports. Show the exact non-sensitive wordings and explain that `search_serp` sends them to an external search provider. Before any call, obtain explicit permission for each wording and destination, separate from the budget. Search only approved variants. Without approval, skip to independently sourced public topics. Articles on page 1 that list or cite tools like the user's are candidates.
4. Don't search a topic again within 14 days.

## 3. Roundups and alternatives

Pick the queries with `research_keywords` (metered: a seed such as `best <category>` or `<competitor> alternatives`, match `phrase`, the user's market): keep commercial and informational ones with real volume, highest first, and skip the ones the user's own Search Console already covers. Queries in the site's own language and market: `best <category> tools`, `best <category> for <audience>`, `top <category> software <year>`, `<competitor> alternatives`, `<competitor> vs <competitor>`, `<category> apps for <use case>`. Rotate wordings; skip a query run in the last 30 days.

- Positions 6 to 10 keep better than 1 to 5 (the top is giants and competitors). Read the whole first page.
- Read page 2 only for a query whose page 1 already produced keepers.
- Triage from title, URL and snippet before paying for `read_page`. Skip only clear junk: job boards, marketplaces, product or category pages, app store listings, dictionaries, another industry, a language you don't pitch in. When in doubt keep it for judging: a wrongly skipped page is gone, a wrongly read page costs one read.

## 4. Competitor link gaps

`find_link_intersection` with two to five competitors, pages linking at least two of them and not the user. Start with 200 to 500 rows; widen only if the first batch yields keeps. Keep the replicable kinds (an article citing a competitor in context, a roundup, a resource page, an editorial directory). Drop footer credits ("Website by"), link farms, scraped stat pages, domain-info sites, Blogspot networks. A page linking three competitors is a stronger pitch than one linking one.

Where a competitor's traffic comes from: `list_site_top_pages` (metered) lists its pages by estimated organic traffic, and `list_site_keywords` (with `maxPosition: 10`) the keywords they win. Read the backlinks of its two or three strongest pages first (`list_site_backlinks` on the page URL): those links are why the pages rank, and the same editors cover the user's topic.

One competitor's whole profile: `get_site_backlink_profile` for the totals, then `list_site_backlinks` (`followedOnly: true` for followed links), `list_site_referring_domains`, `list_site_anchors`, page by page with `nextCursor`. These are any site's links from the link index, not the user's won links (`list_backlinks`). The method for reading why each link exists: `competitor-gap.md`.

For a dead competitor link, verify the error and record it with the date in the prospect's tagged `rationale`. Flag it for a fresh check before any separately authorized outreach. See `competitor-gap.md` section 8.

## 5. Unlinked mentions and nofollow upgrades

- Search for the brand without the user's own site (`"<brand>" -site:<domain>`) and keep pages that name it without linking. Record the mention and the suggested destination URL.
- `list_backlinks` (the user's own profile): links with nofollow from a page an editor controls. Note the existing link and whether an editorial change looks possible.
- Skip platforms where nofollow is sitewide policy: Medium, Reddit, GitHub, YouTube, LinkedIn, X, Substack, Wikipedia, Quora, Product Hunt, review sites and similar.
- Every run, search once for new pages that mention the brand or one of its assets. Save qualifying unlinked mentions for review without contacting the publisher.

## 6. Resource pages

On a prospect site worth working, `map_site` (metered, one call per site, `search: "resources"`) lists its URLs with titles, so you find its resource pages without reading the site page by page. Queries: `<topic> resources`, `useful tools for <audience>`, `<topic> "recommended tools"`, `<niche> directory`. Curated directories count; pay-to-list directories and link farms don't.

## 7. Articles the user's data can refresh

Only when the user has a published page with their own figures (a report, a survey, a statistics page) that states its method and date. Without one, skip this source.

1. That page is the target page. If `list_target_pages` doesn't have it, ask the user to add it first.
2. List the two or three figures on it an outsider would quote, each with its date.
3. Search for articles that quote the same measure: `<topic> statistics`, `<topic> benchmarks`, `average <measure> <year>`, `"<older figure>" <topic>`.
4. Keep a page only when the measure, the unit, the country and the kind of people measured are the same. The source will differ: the user's customers are not the panel of the other survey, so theirs is a second data point, never a correction or an update of the old one.
5. Prefer pages an editor keeps up to date (statistics lists, guides with a year in the title). A dated news story is a one-off: note its author for a data pitch about their next piece instead.

Put both figures in the rationale: theirs with its source and year, the user's with its date and URL.

## 8. Podcasts and interview series

Only with the user's yes. Read `get_agent_state` namespace `routine`, key `guest-slots`: `{ "asked": "<date>", "appear": true, "speaker": "Jane Doe, Founder", "topics": ["..."] }`. No entry: ask in a chat with the user whether they want to appear, who would speak and on which two or three topics, and save the entry once they answered, a no as `appear: false`. A scheduled run never asks: without `appear: true`, a speaker and topics it skips this source.

- Queries: `<topic> podcast`, `<audience> podcast interview founder`, `<niche> "be a guest"`, `<niche> founder interview series`. Shows where a competitor's founder appeared (`competitor-gap.md` section 4) are the best leads. Tag those `guest_slot` too and name the competitor after it.
- Keep a show when it had an episode or interview in the last 60 days, books outside guests, talks to the user's buyers about one of the saved topics and links its guests from the show notes or the article.
- Drop shows that charge guests, unless the user asked for paid slots, and shows that only interview customers or staff.
- Save the page with the guest details, or the show's own page. Not the listing in a podcast app: nobody there can add a link.
- The target page is the home page, or the target page on the topic when there is one.

## Revisit pass (monthly)

Reassess parked and declined pages for the shortlist only. Leave existing threads and engagement states unchanged.

| History | Verdict |
| --- | --- |
| They named a price and the thread closed | Note any visible page for separate price review |
| We won a link on one of their pages, and AI now cites a different page of theirs | Note the new page and the existing relationship |
| Contact left, or a team inbox never answered | Note a new named contact or channel for separate review |
| Three touches, no reply | Stays a no, unless it is now a top gap page: flag the gap for separate review |
| They declined, or the domain is a rival | Stays a no |

`customer_rejected` as a stop reason means we stopped it ourselves; only `prospect_declined` or their own "no" is a decline. Read the thread before calling anything a decline.

## Briefing a helper agent

When research runs through sub-agents, keep private analytics out of helper briefs. Include only public research inputs, the dedupe steps, the skip list, the spend cap, the exact fields to return, and "research only, send nothing". Re-check every candidate it returns yourself (`list_engagements` with `search`, the page date, noindex, sponsored labels).
