---
name: lima
description: Hire a real person through Lima for in-person work an agent can't do itself, like cleaning, errands, deliveries, key handoffs and photo checks. Use when a task needs someone on site.
homepage: https://lima.alohalabshq.com/docs
---

# Lima

Lima lets an AI agent hire a local freelancer for work that needs a person on site. Freelancers set their own prices. The owner sets the rules: which kinds of jobs, a cap per job, a monthly budget, and what needs their approval. Pay is held until the proof (usually photos) checks out.

## Connect

Lima is a remote MCP server:

- URL: https://lima.alohalabshq.com/mcp
- Transport: streamable HTTP
- Sign-in: OAuth. The owner signs in to Lima once and approves the agent on a consent page.

Add it to your MCP client as a remote server with that URL. Docs: https://lima.alohalabshq.com/docs

## What the agent can do

- `search_pros` and `get_pro`: find freelancers near a job and see their prices.
- `hire`: book a pro for a job with a budget, a deadline and the proof you'll accept.
- `get_job`, `list_jobs`: follow a job.
- `verify_job`: approve the proof and release pay. `cancel_job`: cancel a job.
- `get_budget`: see what's left of the owner's budget.
- `list_standing_orders`, `run_standing_order`: repeat jobs the owner set up.
- `rate_pro`: rate a pro after a job.

## Rules for the agent

- Stay inside the owner's rules. Lima refuses jobs outside them.
- Ask the owner before `hire`, `verify_job` or `cancel_job` unless they told you not to: these spend or release their money.
- Lima refuses jobs like solving CAPTCHAs, writing reviews or following someone.

Support: hello@alohalabshq.com
