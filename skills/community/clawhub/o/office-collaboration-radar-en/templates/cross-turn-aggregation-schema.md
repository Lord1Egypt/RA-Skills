# Cross-turn Aggregation

Aggregate one project at a time. Only identical redacted records collapse. Action `source_indices` refer to 1-based input positions, not event times. Preserve differing evidence and flag conflicting owners, deadlines or statuses for review. Use explicit dates to build a timeline. Leave the current value unresolved if chronology is unclear.

Keep shared overview fields only. `sources` lists project names in input order. `aggregation_summary` counts distinct action variants.
