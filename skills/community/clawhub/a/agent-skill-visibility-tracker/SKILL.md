---
name: agent-skill-visibility-tracker
description: "Measure skill discovery, repository traffic and adoption from authorised aggregate data. Use for baselines, source attribution and change reports."
---

# Measure adoption
Create a private ledger keyed by date range, UTC capture time, owner, repository, skill slug, source and metric. Use permissioned aggregate reports and public directory observations. Preserve the source window and time zone. Keep page views, unique visitors, clones, unique cloners, stars, installs, impressions and clicks separate. Do not add bundle and standalone installs as distinct people.

Record missing access, unavailable rows and censored counts as unknown. Only an explicit zero is zero. Compare like-for-like non-overlapping windows with the same coverage. Show counts and absolute change. Percentage change from zero is undefined. For search CTR divide total clicks by total impressions when impressions are positive. Never sum daily unique visitors into period uniques.

Return one evidence row per metric, coverage gaps and the next measurement window. Never collect individual identifiers, generate artificial usage or create schedules without permission. Example: 20 views and three clones cannot establish three installs or an install conversion rate.
