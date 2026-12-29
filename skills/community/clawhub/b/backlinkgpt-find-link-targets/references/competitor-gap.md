# Competitor gap: mining by why each link exists

Competitor link profiles are a deep stream of targets, with a catch: most pages in them get no search visits at all (in one rescan, 264 of 275 scored pages had none), so judge every page, never the domain. In the BacklinkGPT engine's 90-day data, pages mined from competitor profiles were kept more often than keyword search pages (34% vs 25%), replied about twice as often per contacted page (19% vs 8%), and brought in half of the links won in that period.

The method: find pages that link to several competitors and not the user, keep the replicable ones, understand the mechanism behind each link, and mine more from the competitors whose pages actually answer.

## 1. Choose the competitors

Start from `list_competitors`. Every listed competitor can be mined whatever its role (`no_contact` competitors are mined as seeds, never contacted).

Add the vendors that actually win the user's searches:

- Privately rank site-wide queries from `list_search_console_queries` (last 28 days) or a user export. For up to five non-sensitive terms, apply the Search Console privacy rule in `SKILL.md` before any call. Show the exact terms privately and explain that `search_serp` sends them to an external search provider. Only look up explicitly approved terms. A spend budget alone grants no disclosure permission. Without approval, continue with listed competitors. Propose new vendors from the top 10 to the user before classifying them (`create_competitor`).

Pick three to five per run:

- Close competitors that rank for the user's queries.
- At least one older or bigger incumbent (usually `seed_only`). Their profiles are the deepest: years of roundups, comparisons and press.
- Never-mined competitors before re-mining the same ones, unless one has clearly proven itself (step 7).

## 2. Run the intersection

`find_link_intersection` (metered, per 1,000 rows). It quotes first; confirm with `confirm: true` inside the budget.

- Ask for pages linking to at least two of the chosen competitors and not to the user. Two-or-more is the strongest filter there is: a page that cites three rivals is a list in all but name.
- Then, if budget allows, a single-competitor run for the one competitor closest to the user.
- Start with 200 to 500 rows. Widen only if the first batch yields keeps.
- Prefer followed links where the data shows rel.

## 3. Bucket by replicability

For each source page, decide the bucket and whether the user could plausibly get the same link:

| Bucket              | Examples                                            | Replicable when                            |
| ------------------- | --------------------------------------------------- | ------------------------------------------ |
| editorial_citation  | an article that cites the competitor in context     | the article's topic fits a target page     |
| roundup_or_listicle | "best X tools", "X alternatives", comparisons       | the user is the same kind of product       |
| resource_page       | curated links pages, "useful tools" pages           | the topic fits                             |
| profile_hub         | startup and tool directories with editorial entries | the hub accepts the user's kind of product |
| junk                | PBN pages, footer credits, scrapers, stat farms     | never                                      |

Junk signs: "Website by" or "Made by" footer credits, many sources from DR 0 to 5 sites, link-selling anchors, casino or pharma anchors, Blogspot networks, Google redirect URLs, domain-info and "site worth" pages, scraped directories that list thousands of domains.

## 4. Why did the competitor get the link?

Read the anchor and the sentence around it (`read_page`, metered, for the promising ones). The mechanism decides who acts:

| Mechanism                         | Signal                                     | Who acts                                                                |
| --------------------------------- | ------------------------------------------ | ----------------------------------------------------------------------- |
| Listed in a roundup or comparison | a numbered or headed entry                 | Outreach: add_to_list                                                   |
| Cited as a tool in a guide        | a mention in a how-to step                 | Outreach: editorial_mention_link                                        |
| Collected on a resource page      | a links list                               | Outreach: resource_link                                                 |
| Cited for data or a study         | "according to <competitor>'s report"       | The user needs a citeable asset first; then outreach                    |
| Integration or partner page       | "integrates with", partner directory       | The user, only if a real integration exists                             |
| Customer story or testimonial     | the publisher is the competitor's customer | The user's own customers, not outreach                                  |
| Guest post by competitor staff    | author bio links home                      | Outreach: guest_contribution, only if the user wants to write articles  |
| Podcast or interview              | episode page, show notes                   | A lead for `sources.md` section 8: its checks decide, not this page     |
| Webinar                           | a joint event page                         | A PR task for the user                                                  |
| Award or "top startups" list      | application-based list                     | An application task for the user                                        |
| Sponsorship or conference page    | sponsor logos                              | Paid sponsorship, not outreach                                          |
| Directory submission              | submit-your-tool sites                     | A submission task for the user (check it is editorial, not a link farm) |

Write the user's tasks into the run's summary; only prospect rows go on.

## 5. Read the domains that matter

For high-value domains (DR 50+, or the ones linking to three or more competitors), check the authority is real before spending outreach on them. `get_site_metrics` (metered) gives DR, traffic and referring domains:

- **clean**: real editorial citations, topical sites, natural anchors
- **mixed**: some junk around a real core
- **inflated**: authority mostly from footer credits or client links, traffic far below what the DR suggests (DR 25+, under 2,000 visits a month, under 0.3 visits per referring domain)
- **sketchy**: PBN or manipulation signals

Inflated and sketchy domains are worth a free ask at most, never money. A clean DR 45 beats a noisy DR 56.

## 6. Judge, dedupe, record

1. `list_prospects` by URL and domain. Skip anything already in memory.
2. Judge each prospect row with `judge-link-targets`. Links to competitors raise placement and win odds in the score (each competitor linked with a followed link, up to three).
3. Record keeps with `create_prospect`: source `competitor_intersection` and notes in the rationale, naming the competitors linked and the mechanism, for example `links toggl.com, harvestapp.com (followed) in "Best time trackers" list, entry format: name + one line`. For a podcast or interview, save the show's own page, never the competitor's episode, tagged `guest_slot`.

## 7. Mine by yield

Keep a small table in agent state (`set_agent_state`, namespace `routine`, key `competitor-yield`), per competitor:

| Competitor | Last mined | Pages kept | Contacted | Replied | Won |
| ---------- | ---------- | ---------- | --------- | ------- | --- |

Each run, mine the competitor whose pages kept and replied best per page, shrunk toward the average when it has few pages (a competitor with 2 kept pages out of 3 is not yet better than one with 20 of 60). Explore never-mined competitors first while nothing proven beats them. Rest a competitor for a few weeks after a run that produced no keeps.

## 8. Evidence for the shortlist

For a list linking to several competitors, record the entries, their format and how the user's product fits. Avoid claims that the page omits the user unless verified.

**Dead competitor links.** Check the URL yourself. Record the observed error, date and a possible replacement page in the prospect's tagged `rationale`. Flag the link for a fresh check before any separately authorized outreach.

## Budget

A typical run: 500 rows of intersection, 30 page reads and 15 metrics lookups for 10 to 15 judged targets. Quote first and stay inside the run's spend budget.

## Output

1. Prospects with verdict, suggested change, competitors linked, mechanism.
2. Tasks for the user: profiles, directories, PR, integrations, assets worth creating (with the competitor link that shows why).
3. The updated yield table.
