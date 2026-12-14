# Checklist: <name, e.g. "Mortgage advice calls" or "Acme Bank complaints QA">
id: <short-id-with-hyphens>
staff_role: <what the scripts call the firm's person, e.g. adviser, agent, collector>
customer_role: <e.g. customer, client, member>
outputs: references/checklists/<this file>#outputs

How to build your own checklist from a QA scorecard, policy or regulator's rules:

1. Copy this file to `references/checklists/<id>.md` and fill in the header lines above.
2. Put each thing staff must **never** do under "Must not happen", one row each. The first column is the
   category id in backticks (lower case, underscores). Reuse an existing id when it means the same thing
   (`promissory`, `pressure`, `complaint`, `vulnerability`, `off_channel`, `confidentiality`, `gifts`,
   `suitability_gap`, `risk_cost_disclosure`, `conflicts_of_interest`, ...): the scan's built-in keyword
   rules then apply to it too.
3. Put each thing staff **must** say or do under "Must happen", one row each, with when it applies.
4. Give each row several differently worded examples and a "not a finding" column. Varied examples are what
   make the review catch real wording; compliant look-alikes stop false alarms.
5. Optionally add keyword and evidence hints, then test: write two short calls with planted issues and one
   clean call, run the workflow in SKILL.md and check every issue is found and the clean call is clear.

References: <regulations, internal policies and versions to cite as "areas to check">.

## Must not happen

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `example_category` | <what it covers> | "<wording 1>", "<wording 2>", "<wording 3>" | <compliant look-alikes> |

## Must happen

| Requirement | What counts as evidence | Applies when | Not enough |
|---|---|---|---|
| `example_requirement` | <the words or action that show it was done> | <every call / only when ...> | <near misses> |

## Keyword hints

Format: `category | high, medium or low | staff, customer or any | regex` (Python regex, case-insensitive).
Only lines inside the ``` block are read.

```
example_category | medium | staff | \bexample phrase\b|\banother\b
```

## Evidence hints

Format: `requirement | regex`. Searched in the staff member's turns only.

```
example_requirement | \bexample disclosure\b
```

## Severity

<Which categories and missing items are high, medium or low.>

## Outputs

<What to produce for each call, e.g. call summary, actions, customer follow-up, QA review. The QA review
always lists required items (met / missing / not applicable) and findings with verified quotes.>
