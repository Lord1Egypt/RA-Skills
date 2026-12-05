# AI search: crawlers, referrals and AI Overviews

> Part of the visdenda-agent skill. Back to https://visdenda.com/skills/visdenda-agent/SKILL.md.
> Read this when the task matches: Read what AI bots actually did; do not treat an empty sample as absence.

## Start from observed behavior

`get_ai_visibility` with `view=traffic` reads probe data for the last 7, 28 or 30 days: hits by agent, previous-window
delta, markdown negotiation, machine-file reads, AI referral hosts and robots violations.
If the site has no probe data it returns `na` with a reason. That is not zero traffic and
not proof that AI bots ignore the site.

`get_site` with `view=crawler_gaps` adds the actionable layer: paths AI/search crawlers requested that 404/410,
paths blocked by robots or 403, and whether robots.txt / llms.txt / sitemap.xml were fetched.

## AI Overviews

AI Overview sampling has been removed from the product. There is no AI Overview view,
research call or sample trend. Do not claim AI Overview presence, citations or click impact.

## CTR

When a query has impressions but a low CTR, check the SERP features and intent before blaming
the title. Do not infer an AI Overview effect: no AIO samples are collected.

## What to report

- Crawler access: which agents came, which paths were blocked or missing, and the evidence.
- Referrals: which AI hosts sent sessions and how the previous window compares.
- Machine files: whether robots.txt / llms.txt / markdown were read at all.

Never claim a ranking inside an AI answer, a citation rate, or "AI traffic is down" unless the
tool returned that exact evidence. If the plan does not include live sampling, say so.

## Action and verification

- Blocked path → unblock only when the user wants that agent; re-check with `get_site` (`view=crawler_gaps`).
- Missing path → create/redirect, then verify with a fresh probe read.
- llms.txt/robots gap → fix the file, then confirm crawler reads.
- AI Overview measurement is not available; do not promise a citation.
