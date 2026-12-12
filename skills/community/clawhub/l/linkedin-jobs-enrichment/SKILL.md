---
name: linkedin-jobs-enrichment
description: Scrape live LinkedIn and 6-in-1 ATS (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Remotive) tech jobs without cookies or login, then enrich hiring companies with live website emails, tech stacks, USD salaries, and B2B lead scores via @clearstream Apify Actors.
summary: Cookie-free LinkedIn & ATS job scraping enriched with hiring company emails, tech stacks, and normalized USD salaries.
version: 1.0.0
tags:
  - lead-gen
  - linkedin
  - recruiting
  - b2b-sales
  - apify
keywords:
  - linkedin jobs scraper
  - company email enrichment
  - hiring signals
  - ats jobs api
  - b2b lead list
  - apify clearstream
use_cases:
  - Build a B2B outbound list of companies actively hiring for a specific role with verified website emails and tech stack
  - Aggregate remote engineering jobs with normalized USD salary bands across LinkedIn, Greenhouse, Lever, and Ashby
  - Monitor competitor hiring velocity and department growth without LinkedIn login or cookie ban risk
---

# LinkedIn Jobs & Hiring-Company Enrichment Pipeline

Extract real-time job postings without LinkedIn cookies or account risk, and enrich each hiring company with live website contact emails, 40+ tech stack signatures, normalized USD salaries, and an A+..D B2B lead score.

## Apify Actors Used (`@clearstream` — Pure-HTTP, 256 MB RAM)

This skill uses three public Apify Store Actors from `@clearstream` (billed to the Apify account/keys executing the run; failed or empty items are billed `$0`):

1. `clearstream/linkedin-jobs-realtime-api` — Cookie-free public LinkedIn job search with freshness filters (`r3600`, `r86400`, `r604800`), remote/hybrid filters, normalized USD salaries, 65+ extracted skills, and direct ATS apply URLs.
2. `clearstream/linkedin-company-scraper-api` — 3-in-1 LinkedIn company profile + live website email/phone/social crawler + 40+ tech stack detector + A+..D B2B lead score.
3. `clearstream/ats-tech-jobs-boards-api` — Optional 6-in-1 ATS board aggregator (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Remotive) for pulling every open role straight from target startups' career pages.

## Zero-Install MCP Option

If the user has Apify MCP connected, call the Actors directly via Streamable-HTTP MCP:
`https://mcp.apify.com/?tools=clearstream/linkedin-jobs-realtime-api,clearstream/linkedin-company-scraper-api,clearstream/ats-tech-jobs-boards-api`

## Workflow Steps

1. **Clarify the target:** Ask the user for:
   - Role/keywords (e.g., `"AI Engineer"`, `"RevOps Manager"`, `"Staff Backend Engineer"`)
   - Location (e.g., `"United States"`, `"London, United Kingdom"`)
   - Posted timeframe (`r86400` = past 24h, `r604800` = past week, or empty for any time)
   - Max jobs (recommend `10–25` for a fast first batch)
   - Whether to enrich top hiring companies with website emails & tech stack (`true` by default)
2. **Fetch live jobs:** Run `scripts/enrich_jobs.py` (requires `APIFY_TOKEN` environment variable, or call `clearstream/linkedin-jobs-realtime-api` via Apify tool/MCP) with `keywords`, `location`, `publishedAt`, `maxResults`, and `includeDetails: true`.
3. **Deduplicate hiring companies:** Extract unique `companyUrl` values from the returned jobs (up to 15 unique companies per initial pass so costs stay predictable).
4. **Enrich companies (3-in-1):** Call `clearstream/linkedin-company-scraper-api` with `companyUrls` and `enrichWebsiteContacts: true` to pull headcount, industry, homepage/contact emails, tech stack, and B2B lead grade (`A+` to `D`).
5. **Deliver a clean decision table:** Join jobs + company enrichment by company name/URL and present a Markdown table (plus optional CSV) containing:
   - Job Title, Company, Location, Work Mode, Normalized USD Salary, Top Skills, Direct Apply URL, Company Emails, Detected Tech Stack, and Lead Grade.
6. **Optional ATS deep-dive:** If the user wants ALL open roles at a specific startup, run `clearstream/ats-tech-jobs-boards-api` with `greenhouseBoards`, `leverCompanies`, or `ashbyBoards`.

## Output & Cost Discipline

- Always start with a bounded batch (`10–25` jobs) before scaling up.
- Never fabricate emails, salaries, or company metrics — report `null` or `"not listed"` when absent from live data.
- Set `onlyNewItems: true` on recurring monitoring runs so unchanged jobs incur zero duplicate extraction cost.

## References

- **ClearStream Apify Store (10 Live Pure-HTTP Actors):** https://apify.com/clearstream
- **Open-Source MCP Server:** https://github.com/clearstream-api/clearstream-mcp
- **Interactive Docs:** https://clearstream-api.github.io/clearstream-mcp/
