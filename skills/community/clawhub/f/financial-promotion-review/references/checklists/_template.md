# Checklist: <name, e.g. "Acme Bank savings promotions" or "EU UCITS fund marketing">
id: <short-id-with-hyphens, same as the file name>
applies_to: <which promotions and audiences>
outputs: references/output-template.md

How to build a checklist from your firm's marketing policy, an approval checklist or a regulator's rules:

1. Copy this file to `references/checklists/<id>.md` and fill in the header lines.
2. Under "Must not", one row per thing a promotion must never do. The first column is the category id in
   backticks (lower case, underscores).
3. Under "Must include", one row per required statement, with when it applies. End the row with `prominent`
   if small print alone isn't enough, otherwise `any`.
4. Give each row several differently worded examples and a "not a finding" column: varied examples make the
   review catch real copy, and compliant look-alikes stop false alarms.
5. Optional sections below: keyword hints flag segments for a closer look; trigger hints say which content
   makes a requirement apply (e.g. a performance figure makes the past-performance warning apply); evidence
   hints point at candidate wording; exact wording lists prescribed text that must appear word for word.
   Only lines inside the ``` blocks are read.
6. Test it: write two short promotions with planted problems and one clean one, run the workflow in SKILL.md
   and check every problem is found and the clean one passes.

Rule areas: <regulations, internal policies and their versions; cite them as areas to check>.

## Must not

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `example_category` | <what it covers> | "<wording 1>", "<wording 2>", "<wording 3>" | <compliant look-alikes> |

## Must include

| Requirement | What counts as evidence | Applies when | Not enough | Prominence |
|---|---|---|---|---|
| `example_requirement` | <the wording that shows it> | <always / only when ...> | <near misses> | prominent |

## Keyword hints

Format: `category | high, medium or low | regex` (Python regex, case-insensitive).

```
example_category | medium | \bexample phrase\b
```

## Trigger hints

Format: `requirement | regex`.

```
example_requirement | \btrigger phrase\b
```

## Evidence hints

Format: `requirement | regex`.

```
example_requirement | \bexample disclosure\b
```

## Exact wording

Format: `requirement | prescribed text` (one line per acceptable version).

```
example_requirement | The exact sentence the rules prescribe.
```

## Severity

<Which categories and missing items are high, medium or low.>

## Outputs

Use `references/output-template.md` (or describe your own).
