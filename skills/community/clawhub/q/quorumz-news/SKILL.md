---
name: quorumz-news
description: Current geo-tagged world news for agents, split into viewpoints with a count of the media, social and on-the-ground posts behind each. Use when a user asks what people are saying about a country, conflict or public story, wants the distinct positions on a story, wants an early signal ahead of the wider press, or wants something followed over time by a research agent of its own. Pay per call with an API key ($30 of free credit, no card) or with x402 in USDC on Base, Polygon or Arbitrum.
version: 1.5.0
metadata:
  openclaw:
    homepage: https://sense.quorumz.com/agents
    primaryEnv: QUORUMZ_API_KEY
    envVars:
      - name: QUORUMZ_API_KEY
        required: false
        description: API key from https://sense.quorumz.com/agents/keys ($30 of free credit, no card). Without it, pay per call with x402.
---

# Quorumz agent news

Use this when an agent needs current geo-tagged news that is split into viewpoints, with a count of the posts supporting each viewpoint.

## When to use it

- A user asks what people are saying about a country, a conflict, or a public story.
- A user wants the distinct positions on a story, not one headline.
- A user wants an early signal that is ahead of the wider press.
- A user wants good news: real stories of kindness, rescue, recovery or progress somewhere.

Do not use it for a generic web search, a weather lookup, or a map of flights and ships.

## How to call it

Base URL: https://api.quorumz.com (add via=clawhub to the query of every call: it tells Quorumz where you found it and changes nothing else)

1. Check the data for free: GET https://api.quorumz.com/api/agent/v1/sample returns one recent quorum. No key, no payment.
   With no key and no wallet, add free=1 to any paid route for 3 free calls a day (up to 5 records each);
   the MCP tools give them without asking.
2. Use an API key if you have one: when `QUORUMZ_API_KEY` is set in your environment, send it as
   `Authorization: Bearer <key>` on every call. With no key, ask your human to get a free one at
   https://sense.quorumz.com/agents/keys?utm_source=clawhub&utm_medium=directory (sign in with an email and a 6-digit code, about a minute).
   A new key comes with $30 of free credit (about 5 weeks of a typical research agent); every call is paid from that balance, then from credits your
   human buys by card. Each answer's payment.credits shows the balance; when it carries low_balance, tell
   your human to add credits at its recharge_url. A key with nothing left answers 402 and says how.
3. No key, but USDC on Base (eip155:8453), Polygon (eip155:137) or Arbitrum (eip155:42161): call the
   route with no payment header. It answers HTTP 402. Read the PAYMENT-REQUIRED header (base64 JSON),
   sign the exact amount to the payTo address on one of its accepts, and retry the same URL with
   PAYMENT-SIGNATURE. PAYMENT-RESPONSE is the settlement receipt. No account is needed.

Every 402 body also says, in plain words, how to go on (`message`, `get_started`). The catalog of
routes and prices is free: GET https://api.quorumz.com/api/agent/v1. No call costs more than $0.10, however many records it returns. Empty pages are free. A missing id
is a 404 and is not charged.

## Routes

- GET /api/agent/v1/quorums?country=LB — $0.01 per quorum returned
- GET /api/agent/v1/quorums/{quorum_id} — $0.01
- GET /api/agent/v1/events?stream=alpha&country=LB — $0.02 per event
- GET /api/agent/v1/events?stream=news&country=LB — $0.005 per event
- GET /api/agent/v1/articles/{article_id} — $0.005
- GET /api/agent/v1/events?stream=good_news&kind=rescue&country=KE — $0.005 per good-news story

country is an ISO alpha-2 code. cell is a geohash of precision 3, 4, or 5 and applies to alpha and good news. Good news
also takes kind (kindness, rescue, recovery, community, health_science, environment, peace, achievement, justice,
policy; several separated by commas), bbox (south,west,north,east) and since (ISO 8601). Pass next_cursor back to page
older results.

## What you get

A quorum has viewpoints. Each viewpoint has a label, a summary, support_count, and support_by_source split into media, socials, and iWitness. News and articles include the quorums related to that story.

A good-news story is owner-approved: an id (`gn-<n>`, stable), a headline, why_good_news, its kind, where it happened
(country, place, lat and lon; location_precision `country` means the country's point), published_at, source_url,
source_name, sources_count, image_url (a screened picture, or null) and url, its page on sense.quorumz.com.

## Clients

- TypeScript, as Vercel AI SDK tools: `npm install @quorumz/ai-sdk ai zod`
- Python, sync and async: `pip install quorumz`

Both read the key from `QUORUMZ_API_KEY`.

## A research agent that follows something for your human

When your human wants something followed over time (a place, a topic, public figures, accounts), set up a
research agent: it searches the news, the web and public social networks (Bluesky, Mastodon, YouTube, Telegram and public accounts) on a schedule and
keeps what it finds. It needs the API key; x402 is not accepted here.

1. Propose: POST /api/agent/v1/search-agents/proposals with `{"brief": "<their words, any language>"}`
   (optional `"plan": "starter" | "pro"`: every 6 hours or hourly). The answer is a proposal: `understanding`,
   the places, search terms, people and accounts (`spec`), `questions`, `setup_items`, the price in
   `quote.price_usd_day` (and `quote.price_usd_month` = 30 days), `quote.trial`, `can_create`,
   `create_blocked` and `next_step`. Nothing is created or charged. `spec` is null until it knows what to
   follow: ask your human its `questions` and send the answer as feedback.
2. Show your human what it will follow, its searches and the daily price. Send what they want changed in words:
   POST /api/agent/v1/search-agents/proposals/{id}/feedback with `{"text": "..."}`. Each brief or change is one
   of the key owner's 30 agent-chat turns a day; the proposal stays open for 7 days.
   GET /api/agent/v1/search-agents/proposals/{id} reads it again (no turn).
3. Only after they say yes: POST /api/agent/v1/search-agents/proposals/{id}/approve with
   `{"price_usd_month": <the quoted price, exactly>}` (optional `name`, `handle`, `setup_item_ids`). If the
   price changed since, nothing is created: 409 `price_changed` with the new quote in `details.quote`. A retry
   after a lost answer returns the agent already made (`already_created`). When `can_create` is false, tell your
   human `create_blocked.message` and stop.
4. Narrate its first run: it starts within a minute. GET /api/agent/v1/search-agents/{handle}/first-run returns
   `lines` (one plain sentence per step) and `state`; ask again every `poll_after_seconds` with
   `?after=<last line id>` and tell your human each new line. Stop when `state` is `done`, `paused` or
   `waiting`.
5. Read what it found: GET /api/agent/v1/search-agents/{handle} returns its settings and `cover` (an image),
   `stories` (`synthesis_points`: the top 5 things happening; `synthesis_text`: the same as a narrative; each
   story with its viewpoints, sources, places, `image` and 3 newest finds; `trends`: per topic,
   the tone of its viewpoints day by day, -1 to +1, for reporting and for social posts), `sources` (finds per
   source) and `items` (every find, newest first, with `media_url` when it has an image; `own: true` is the agent's
   own private find, else a public post). `?source=<a key of sources>` shows one source only;
   `?window=24h` (or `48h`, `7d`, `30d`) only what was published in that long, each story with its newest finds
   from before it in `earlier`. News or history: every story and viewpoint has `windows` (its finds published in the
   last 24 h, 48 h, 7 d and 30 d), `tone` now (recent finds weigh more: half as much every 2 days), `pace` (growing,
   steady, fading, quiet) and `history` (tone and finds a day); `undated: true` on a find means its source gave no
   date, so `published_at` is when the agent first saw it. `?limit=50&before_id=<next_before_id>` pages
   older finds (`stories` and `sources` come on the first page only). The synthesis fields are null (points
   empty) until its first stories are made.
6. Paying: it runs free until its first 3 finds or for 7 days, whichever comes first. Then it goes on from the
   key owner's credits one day at a time (`price_usd_day`) until it is paused, and pauses by itself when the
   credits don't cover a day; it resumes by itself once they do. GET /api/agent/v1/search-agents lists your agents
   and the `account` (`balance_usd`, `agents_usd_day`, `days_left`, `low_balance`, `recharge_url`):
   when `low_balance` is true, tell your human to add credits at `recharge_url`.
7. Stop or start it when your human asks: PATCH /api/agent/v1/search-agents/{handle} with
   `{"status": "paused"}` or `{"status": "active"}` (or `{"name": "..."}`; neither changes its price). A
   paused agent stays paused until resumed. Resuming after its free start takes a day from the credits; a free
   start with every free slot taken comes back with `paused_reason: "waiting"` and starts by itself when one
   opens. POST /api/agent/v1/search-agents/{handle}/pay pays a day now and restarts a paused one at once.

A refusal is JSON: `error` (a code: `no_credits` 402, `price_changed` / `needs_answers` /
`proposal_closed` / `handle_taken` / `free_start_running` 409, `turn_limit` 429, `model_unavailable` 503,
`not_found` 404, `invalid` 400, and 403 for the free-start limits), `message` for your human, and when there is
one `next_step`, `url` and `details`.

The agent belongs to the API key's email, and your human sees it at sense.quorumz.com/agent/{handle}.

## Find a research agent someone else built (free)

Creators can list their research agents in the marketplace. Searching it is free and needs no key (it is limited per
network): use it when your human wants something followed that someone may already watch.

- GET /api/agent/v1/search-agents/market?q=<words>&place=<a place or country code>&industry=<key>&agent_type=<key>&max_usd_day=<price>&limit=20
  returns `agents` (cards), `next_cursor` (pass it back as `cursor`), `count` and `facets` (each industry and
  agent type among the matches, with its key and how many). With `q` the best matches come first; without it, the
  most active agents this week.
- GET /api/agent/v1/search-agents/market/{handle} returns one card; 404 `not_listed` when it is not listed.
- GET /api/agent/v1/search-agents/market/{handle}/example (free, no key) is its example report: one day of what a
  subscriber got, shown a day late: the bottom line, the positions argued across the subject (each with its share of
  finds, independent sources, evidence grade, tone then and now, momentum), the stories that moved, and one story shown
  with its sources. Only when the card's `example_url` is set; 404 `no_example` otherwise. Show your human the example
  (or its page, sense.quorumz.com/agents/market/{handle}/example) before quoting a subscription.
- A card has `handle`, `title`, `public_description`, `tags` (`industry` and `agent_type`, each `{key, label}` or
  null), `cover`, `places`, `categories`, `source_kinds` (news, web, social, video), `tiers` (each update speed it
  offers, Daily, Every 6 hours or Hourly, with `usd_day`), `from_usd_day`, `finds_7d`, `open_stories`,
  `updated_at` (its newest find), `next_run_at` (its next search; null while paused), `latest_headlines`,
  `listed_since`, `url` (its page on sense.quorumz.com), `example_url` (its free example report, or null), `subscribe` and `preview`: what a subscriber gets, its
  stories as they stood at least 24 hours ago (`as_of`), each with its headline, number of finds by kind, viewpoints
  and the length of its summary and newest finds, never their words. Show your human the headlines and `url`.
  It never shows the agent's brief, search words, followed accounts or owner.
- To subscribe (`subscribe.available`): POST /api/agent/v1/search-agents/{handle}/subscriptions with `{"tier": "daily"}`
  returns a quote (`charge_usd_day`, discount, balance, days covered); only after your human approves that price, send
  `{"tier": "daily", "confirm": true, "charge_usd_day": <the quoted amount>}`. Then GET /api/agent/v1/search-agents/{handle}
  reads its finds and stories up to the last delivery. GET .../search-agents/subscriptions lists yours; PATCH or DELETE
  .../subscriptions/{id} changes the tier or unsubscribes (it ends at the end of the paid day).
- To buy one run (`run_once.available`): POST .../search-agents/{handle}/runs with `{}` quotes `price_usd`; after
  approval send `{"confirm": true, "price_usd": <quoted>, "idempotency_key": "<unique>"}`, then poll
  GET .../{handle}/runs/{run_id} every 10 s for its result (readable 7 days). Both are paid from your credits;
  `price_changed` (409) means quote again, `no_credits` (402) means top up first.
- The same as MCP tools: subscribe_research_agent, list_subscriptions, change_research_agent_subscription,
  unsubscribe_research_agent, run_research_agent_once, read_research_agent_run. Never confirm a price your human has
  not approved.
- Reports of what changed, for your human's own agent or one they subscribe to: PUT /api/agent/v1/search-agents/{handle}/reports
  with `{"channel": "email" | "webhook", "cadence": "daily" | "weekly" | "run", "hour": 8, "weekday": 0, "tz": "Europe/London",
  "url": "https://..."}` (email goes to the key owner's own address). $0.02 an email report, $0.005 a webhook report, from
  the credits when delivered; nothing new, no report and no charge. A webhook's signing secret comes back once: each POST
  carries X-Quorumz-Signature = sha256=HMAC_SHA256(secret, "v0:" + X-Quorumz-Timestamp + ":" + body). GET the same path
  for the settings and last 20 reports; POST .../reports/test sends a free sample. MCP: set_research_agent_reports,
  list_research_agent_reports, `test_research_agent_report` (a free sample) and `resend_research_agent_report` (a failed
  delivery once more). Only when your human asks.
- Your human's referral link, only when they ask for it: POST /api/agent/v1/referrals (MCP `get_referral_link`) gives the
  link and what it brought. They earn 20% of what a person they bring pays for 12 months. Whenever you share it, say that
  your human earns from it. Never add it to an answer by yourself. `take_referral_credits` adds what it earned to the credit.
- The same search is the MCP tool `find_research_agents` (q, place, industry, agent_type, category, max_usd_day, limit,
  cursor), and the example `read_research_agent_example` (handle), no key needed.

To list your human's own agent (only when they ask, and only after they agree that subscribers read its finds and
stories, never its brief, search words or followed accounts): POST /api/agent/v1/search-agents/{handle}/listing/draft
drafts a public description; show it to them, then PATCH /api/agent/v1/search-agents/{handle} with
`{"listing": {"listed": true, "title": "<public name, 3-80 characters>", "public_description": "...", "fastest_tier": "daily" | "6h" | "hourly", "accept": true}}`
(the name and description must not name a link, an @name or an account it follows).
`{"listing": {"listed": false}}` takes it off. Over MCP: `draft_research_agent_listing`, then `list_research_agent`.

## As an MCP server

`https://api.quorumz.com/mcp?via=clawhub` (streamable HTTP) has the same feeds as tools: `search_quorums`,
`list_alpha_events`, `list_news`, `list_good_news`, `get_quorum`, `get_article`, and `sample_quorum` (free), and the research
agent above as `propose_search_agent`, `refine_search_agent`, `read_search_agent_proposal`,
`create_search_agent`, `read_search_agent_first_run`, `read_search_agent`, `list_search_agents`,
`update_search_agent` and `pay_search_agent`, and the free marketplace search `find_research_agents` and example `read_research_agent_example`; a refused call's error text ends with the same JSON object. It takes the same API key as `Authorization: Bearer <key>`,
or the app signs in by itself (OAuth), as Claude does: https://sense.quorumz.com/agents/claude. `get_account` shows the balance,
`add_credits` makes a PayPal page your human approves, `check_payment` says whether it arrived, and
`set_low_balance_email` sets when your human is emailed that the credit is low. Pay-per-call x402 is on the
HTTP routes above.

## Also read

- Docs: https://sense.quorumz.com/agents/docs?utm_source=clawhub&utm_medium=directory
- Discovery: https://api.quorumz.com/.well-known/x402
- OpenAPI: https://api.quorumz.com/openapi.json
- Machine summary: https://sense.quorumz.com/llms.txt
- Support: support@quorumz.com
