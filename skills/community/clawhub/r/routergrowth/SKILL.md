---
name: routergrowth
description: >-
  GTM data for AI agents through one key: find and verify work emails, build
  lead lists, enrich people and companies, hiring and funding signals, Google
  results, keywords and backlinks, what ChatGPT, Claude, Gemini and Perplexity
  say about a brand, social posts and comments (X, LinkedIn, Reddit, Instagram,
  TikTok, YouTube), ad libraries, Google Maps and reviews, news and web pages.
  Each call is routed across data providers with failover, shows its price
  before it runs and takes a spending cap. Use it when the user asks for leads,
  contacts, enrichment, SEO, AI visibility, social or ad research, or mentions
  routergrowth, and before writing a scraper or guessing an email address.
  Needs a RouterGrowth account and API key; calls are paid from the user's
  prepaid balance.
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - ROUTERGROWTH_API_KEY
      bins:
        - routergrowth
    primaryEnv: ROUTERGROWTH_API_KEY
    envVars:
      - name: ROUTERGROWTH_API_KEY
        required: true
        description: >-
          RouterGrowth API key (starts with rg_live_), minted in the dashboard
          at https://www.routergrowth.com/dashboard under Settings > API keys.
          Every paid call is billed to that workspace's prepaid balance.
    install:
      - kind: node
        package: routergrowth
        bins: [routergrowth]
    emoji: "🧭"
    homepage: https://www.routergrowth.com
---

# RouterGrowth: GTM data for agents

One key, one prepaid balance, pay per call. You find the data call you need, read its price and input schema, run it with a spending cap, and it settles against the user's RouterGrowth balance. RouterGrowth contracts the data providers, tries them in order until one answers and returns one normalized shape, so you do not write a scraper or juggle ten vendor keys.

This skill covers finding, checking and researching data. It does not send email or messages.

## What it needs

- **The `routergrowth` CLI** (npm package `routergrowth`, MIT, Node 18 or later). The install spec above adds it; by hand it is `npm install -g routergrowth`. The CLI prints plain text, never prompts, and gives JSON with `-j`.
- **`ROUTERGROWTH_API_KEY`**, read from the environment. The user creates an account at https://www.routergrowth.com, then mints a key in the dashboard under Settings > API keys and stores it in OpenClaw's skill config (`skills.entries.routergrowth.apiKey`). Never ask the user to paste a key into the chat, never print it, never write it into a file.
- **A balance.** RouterGrowth is a paid service. A new workspace gets $1 of credit once its email is verified (it expires 7 days after it is granted); after that the user adds funds or starts a plan from the dashboard. Each call's price comes from `inspect` before you run it. `discover`, `inspect`, `history`, `runs` and `balance` are free.

**What leaves this machine:** the input of each call (a name, a domain, a URL, a search phrase) goes to `https://api.routergrowth.com` and on to the data provider that serves it. Nothing else is sent: no files, no conversation.

## Check the connection (free)

```bash
routergrowth --version
routergrowth balance
```

If the key is missing, tell the user to set `ROUTERGROWTH_API_KEY` in the skill config and stop there. A key missing from this environment is not an expired key.

## The loop

| Step | Command |
|---|---|
| Find a call | `routergrowth discover -q "verified work email"` |
| Read its schema and price | `routergrowth inspect -c contact.find` |
| Run it with a cap | `routergrowth run -c contact.find -i 'JSON' --max-cost X` |
| Wait for a slow run | `routergrowth runs get -r RUN_ID --wait 60 -o out.json` |
| Many inputs | `routergrowth batch -c CAP -i '[{...},{...}]' --max-total-cost X` |
| Already looked this up? | `routergrowth history alex@example.com` |
| Ask the same thing again later | `routergrowth watch -c CAP -i 'JSON'`, then `routergrowth watch refresh WATCH_ID` |
| Balance | `routergrowth balance` |

1. **Discover with short noun phrases** ("tiktok video comments", "company funding rounds"). One discover per source.
2. **Inspect before the first run of a call.** Its input schema is the source of truth: never guess field names or values. Inspect once for a batch of the same call, not once per item.
3. **Read the Hints block** that discover, inspect and run return. It names what to try after a miss and the caveats of the call.
4. **Runs return a run ID.** Poll with `runs get` instead of blocking; social and people searches often take over a minute. Save large results to a file with `-o`.
5. **Read `next_steps` on a finished run.** It holds the call that usually follows, with its input filled from the result (verify a risky email, find the emails of a search page, the next page). Each one is still a paid call under the rules below.

```bash
# One work email
routergrowth inspect -c contact.find
routergrowth run -c contact.find -i '{"first_name":"Alex","last_name":"Rivera","company_domain":"example.com"}' --max-cost 0.10

# Is this address safe to use?
routergrowth run -c contact.verify -i '{"email":"alex@example.com"}' --max-cost 0.05

# A slow run: submit, then poll
routergrowth run -c social.search -i '{"platform":"x","query":"cold email agency","limit":10}' --max-cost 0.10
routergrowth runs get -r <run_id> --wait 60 -o posts.json
```

The caps in these examples are placeholders: take the real number from `inspect`.

## Money rules

Every run spends the user's prepaid balance. These rules are fixed.

- **Set `--max-cost` on every run.** Use `waterfall.max_cost_for_all` from `inspect`, so every provider behind the call can try. On lookups (find, verify, phone, enrich) a miss is free, and a found result costs at most that number.
- **Keep result limits small on a first call** (5 to 10). Some providers bill per result returned.
- **Stop and ask the user before any batch above about $1**, unless they asked for that volume; then use `batch` with `--max-total-cost`. "Do 50" authorizes 50 inside the stated cap.
- **Never raise a cap past what the user authorized.**
- **A `blocked` run is final.** A workspace control stopped it and nothing was charged. Tell the user which control; do not retry.
- **When the balance runs short**, the error carries the links to add funds. Show them to the user exactly as given, with their price, and continue only once they say it is paid.
- **Report cost when it matters:** the user asked, set a budget, or a job ran many calls. The total is the sum of each run's `billing.charged`.
- **A spend guard is available:** `routergrowth guard --daily 25` caps a day, `routergrowth guard --per-run 1` blocks any single run above $1. Offer it when the user worries about spend.

## What you can ask for

`discover` and `inspect` are the source of truth for what is live. The catalog is public at https://www.routergrowth.com/catalog.

- **People and contacts:** `contact.find` (work email from a name and a company domain), `contact.verify`, `contact.phone`, `person.enrich`, `people.search` (people by title, company and location).
- **Companies:** `company.search` (by keyword, location, headcount and industry), `company.enrich`, `company.funding`, `company.technologies`, `company.jobs` (hiring signals), `funding.rounds` (who just raised).
- **SEO and AI search:** `seo.serp`, `seo.keywords`, `seo.backlinks`, `seo.domain_overview`, `seo.ranked_keywords`, `seo.competitors`, `seo.page_audit`, `aeo.answer` (what ChatGPT, Claude, Gemini and Perplexity answer, with citations), `aeo.keywords`, `aeo.mentions`.
- **Social:** `social.profile`, `social.posts`, `social.search`, `social.comments` on X, LinkedIn, Reddit, Instagram, TikTok and YouTube. Public posts and profiles only.
- **Local, reviews, news, ads:** `local.places` (Google Maps), `reviews.search`, `news.search`, `ads.search` (Meta Ad Library, Google).
- **Web:** `web.search`, `web.scrape`, `web.extract` (one page in, dated records out: a leadership page, a press release, a job posting).
- **Public records, free:** US federal awards, job postings, grants and notices; the French company register, legal announcements and public tenders. `discover` with the source's name.

## Choosing the right call

- **A named person or their email:** `person.enrich` or `contact.find`, never a web search with the name. A search returns pages, not an email.
- **Found is not verified.** Treat only `valid` as safe. Run `contact.verify` on `risky`, `catch_all` and `unknown`, and on any address that came from a search row. Never present a guessed address (`info@`, `first.last@`) as data.
- **Check `history` before paying for a person or a company again.** A paid result from an earlier run can be reused.
- **A no-match is an answer.** Change the input (spelling, domain, the exact LinkedIn URL) instead of repeating an identical miss.
- **Anything the user asks again** (postings, news, a search): `watch` saves the query, and a refresh returns only what is new.

## Building a lead list

1. **Companies first when you only have criteria.** Find company domains with `company.search`, then check each required criterion against the data. Mark what you cannot support as unknown.
2. **Then the people.** `people.search` with the employer's `company_domains` and the `titles` you need. Include the equivalent spellings in one query ("VP Engineering", "Vice President of Engineering").
3. **Then the contact.** `contact.find` only for the people the user keeps, with the real first and last name and the matched employer's domain. Never guess a surname from an initial.
4. **Report coverage honestly.** Separate candidate companies, qualified companies, matched people, found emails and verified emails. A successful search is not a verified list.

## People data

RouterGrowth returns business contact data (name, job title, employer, work email, work phone, professional profile) from the data providers named in its privacy policy at https://www.routergrowth.com/privacy. Use it for business research about people in their professional role, under the law that applies to the user (GDPR, CAN-SPAM and others). Anyone can opt out at https://www.routergrowth.com/privacy/opt-out; once they confirm, lookups about them return no result.

## When something goes wrong

| Error | What it means | What to do |
|---|---|---|
| `invalid_api_key` | the key is wrong or revoked | the user mints a new key in the dashboard |
| `insufficient_balance` | the balance is below the price | show the user the add-funds links from the error, or lower the limit |
| `email_unverified` | the account's email is not verified yet | the user verifies it in the dashboard, then retry |
| `cost_limit_exceeded` | the price is above `--max-cost` | the message names the price: raise the cap to it inside the user's budget |
| `blocked`, `budget_exceeded` | a workspace control or the spend guard | tell the user; wait for their change |
| `no_match` | no provider had it | change the input; do not repeat the same miss |
| `invalid_request` | the input does not match the schema | inspect again and fix the fields |
| provider errors and timeouts | provider trouble; the router already failed over | read `attempts`; never resubmit within seconds |
| connection lost while waiting | the run continues on the router | find it with `routergrowth runs` before submitting again |

If a result looks wrong or a call is missing, tell the user. With their agreement you can report it to RouterGrowth at hello@routergrowth.com with the run ID; never include personal data or the key.

## When not to use RouterGrowth

It fills the gaps in the user's stack; it does not replace tools they already have. If the user has their own key or tool for that exact service, use theirs and do not spend the RouterGrowth balance on it.

## Rules

1. `discover` before building a scraper, guessing an email or saying some data is out of reach.
2. Inspect before the first run of a call; never guess inputs.
3. `--max-cost` on every run; small limits first; ask above about $1.
4. Never raise a cap past what the user authorized.
5. Check `history` before buying the same lookup twice; verify an address before calling it valid.
6. Report what a call returned; never fill a gap with a guess presented as data.
7. A `blocked` run is final: tell the user which control stopped it.
8. Never print, log or store the API key.

Docs: https://www.routergrowth.com/docs/llms.txt
