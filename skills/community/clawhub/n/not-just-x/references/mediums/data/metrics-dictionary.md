# Metric definitions and data dictionaries
Use when: data dictionaries, metric definitions, KPI glossaries, field documentation and report column docs.

## Specific checks
- Each entry gives: field or metric name, plain definition, formula or source, unit, grain, allowed values, null meaning, owner and freshness.
- Write the definition so a new analyst can apply it without asking: what is counted, over what window, for which population, with what exclusions. Cut adjectives.
- Keep metric IDs, column names, formulas, filters, units, precision, source names and existing definitions exact unless the user asks to change them.
- If a definition is ambiguous or missing a denominator, ask; do not silently invent a formula, owner or freshness date. Leave `[fill in: owner]` or `[isi: rumus perhitungan?]`.
- Keep limitations and caveats: sources not included, known late-arriving data, timezone, test accounts. A caveat lives next to the definition it qualifies.
- One metric, one definition. If two entries disagree, flag the conflict to the user rather than picking one.
- Keep null and zero distinct: say what null means, and do not describe missing data as zero.
- Use the team's naming language; in Indonesian, translate the plain definition but keep field names, SQL and metric IDs in English if that is how they appear in the source.
- This is a text edit only: never change data, run queries, alter formulas or make product decisions for the user. If a definition is ambiguous, a denominator is missing or two entries conflict, flag it and ask the owner; leave a gap instead of guessing.

## Avoid
- "A data-driven metric that measures engagement holistically", "TBD" left unexplained, "see dashboard" without a link or name.
- A definition with no period or grain ("Active users: users who are active"), or with no null rule.
- Invented ownership, refresh cadence or formula; rounded precision that differs from the source table.

## Example
Before: "Active users: people who use the product. Data-driven and important for tracking engagement."
After: "**active_users_7d** — Number of accounts with at least one completed session in the trailing 7 days, excluding staff accounts and test accounts. Source: `sessions` table, count of distinct `user_id` where `is_staff = false`. Grain: account, daily snapshot. Unit: accounts. Null: no snapshot means the pipeline did not run; treat as unknown, not zero. Owner: Growth Analytics. Freshness: daily by 06:00 WIB. [isi: apakah akun yang baru dihapus ikut dihitung?]"
