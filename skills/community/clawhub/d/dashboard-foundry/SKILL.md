---
name: dashboard-foundry
description: "Design decision dashboards and KPI specifications from data. Use for chart selection, filter contracts and reconciling dashboard totals before implementation."
---

# Dashboard Foundry

## Start with the decision

Identify the operator, action threshold and time horizon. Define a metric contract for every tile with numerator, denominator, grain, timezone, exclusions, freshness and owner. If only a screenshot is available, provide a specification and label calculations untested.

## Design the view

Put the decision and baseline first, then the trend and segment breakdown, then a reconciliation table. Choose lines for time, sorted bars for categories and a table for exact values. Specify default filters, reset behaviour, mobile order, keyboard focus, readable labels and a text alternative. Never rely on colour alone.

## Validate the design

Build a tiny fictional fixture with a duplicate, a missing value and a zero denominator. Recompute totals from source grain under two filter settings. Distinguish no data from zero. Add loading, stale and error states. Return a labelled layout, metric dictionary and expected-versus-observed checks. If asked to build, use the authorised local stack and test it before claiming it renders. Never publish source data or deploy without authorisation.

## Worked example

Two regions convert 1/2 and 9/98. Specify the total conversion tile.

Use 10/100 or 10% when regions are disjoint, with summed counts visible.

**Boundary case** — One visitor appears in both regions. Recompute distinct visitors and converters from the source grain.
