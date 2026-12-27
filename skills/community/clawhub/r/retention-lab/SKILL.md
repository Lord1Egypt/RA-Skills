---
name: retention-lab
description: "Build retention cohorts or evaluate customer reactivation using fixed follow-up windows. Use for churn definitions, mature denominators and return behaviour."
---

# Retention Lab

## Freeze the cohort

Choose entry event, eligible customer ID, timezone, inactivity rule, observation end and return event. Define exact-period versus rolling retention. Separate never-active users from churned users. Deduplicate customers within each period. Use only anonymised counts and retain original group assignment.

## Build and compare

For each acquisition cohort list starters, eligible mature members, returners and rate by age. Leave immature cells blank. For partial follow-up show the exclusion count and avoid comparing unequal horizons. Weight pooled retention by eligible members. For a reactivation test compare assigned treatment and holdout on the same return window, including non-openers. Show incremental returners as rate difference times treated population and subtract reward costs from incremental margin if supplied.

## Interpret

Return the cohort table, a retention definition, one plausible bias and the next test. Require randomisation or a defensible design before attributing lift. Keep model risk scores distinct from observed churn. Do not send campaigns or expose individuals.

## Worked example

80 of 100 customers have completed day 30 and 24 of those returned on that day. Calculate D30.

24/80 gives 30% among mature users, with 20 pending.

**Boundary case** — Return counts include immature customers. Request mature-only counts before reporting the rate.
