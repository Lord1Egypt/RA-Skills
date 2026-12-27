# Schema, rubric and output template

Open this when you build the input files, rate angles, or save corrections.

## Files

`sources.jsonl`, one source record per line (ingest also reads JSON arrays,
CSV with columns such as `id, customer, type, url, transcript`, and Markdown
where each `## source: <id>` or level-2+ heading starts a record followed by
`customer_id:`, `type:` and `url:` lines):

```
{"id": "call-01", "customer_id": "cust-a", "source_type": "sales_call", "url": "https://example.com/calls/1", "text": "..."}
```

Known source types: sales_call, support_ticket, lost_deal, competitor_review,
own_review, reddit, x, forum, survey, interview, other.

`quotes.jsonl`:

```
{"quote_id": "q1", "source_id": "call-01", "text": "Setup took our team three weeks", "angle_ids": ["a1"]}
```

`angle_ids` is optional; angles can also list `quote_ids`. Both are merged.

`angles.jsonl`:

```
{"angle_id": "a1", "angle": "Go live in days, not weeks", "quote_ids": ["q1", "q3"], "proof": [{"text": "Median onboarding is 4 days across 38 accounts", "source": "onboarding export"}], "offer": "Live in 4 days, or we finish setup for you.", "provability": 3, "distinctiveness": 2}
```

`proof` may be a string, a list of strings, or a list of objects. Empty
values and placeholders such as "TBD", "none" or "n/a" count as no proof.

## Verification

A quote passes when its text is found inside its cited source record:

| match | meaning |
|---|---|
| exact | byte-for-byte substring |
| whitespace | same characters after collapsing runs of whitespace and line breaks |
| typography | same after also folding curly quotes, dashes, ellipsis and non-breaking spaces |
| +outer_quotes_ignored | the quote was wrapped in quotation marks that are not in the source |

Anything else fails: changed words, synonyms, fixed typos, changed case,
added punctuation, merged speakers, a missing or wrong source ID. `--strict`
accepts only `exact`. If a quote names a different customer than its source,
the source's customer ID wins and the report notes it.

## Scoring rubric

Frequency: number of unique customer IDs among the angle's verified quotes,
divided by the highest such count across angles. Quotes that failed
verification never count.

Provability (0 to 3):

| rating | meaning |
|---|---|
| 0 | nothing to show |
| 1 | weak or indirect: a single anecdote, a planned feature |
| 2 | real but partial: one case study, an internal log, a policy |
| 3 | strong and showable: measured results across customers, public data, a guarantee |

If omitted, provability is 0 with no proof and 2 with proof.

Distinctiveness (0 to 3) against competitor claims:

| rating | meaning |
|---|---|
| 0 | every competitor says the same thing |
| 1 | common claim, small twist |
| 2 | few competitors say it |
| 3 | only you can say it credibly |

If omitted, distinctiveness is 1 and marked as defaulted.

Score = 100 x (0.4 x frequency + 0.3 x provability / 3 + 0.3 x distinctiveness / 3).

## Proof gate

An angle is offer-ready only if all hold:

- at least one verified quote supports it
- it has at least one real proof item
- provability is above 0
- corrections do not exclude it

Blocked angles are listed with reasons, never exported as offers.

## corrections.json

```
{
  "customer_aliases": {"jane-call": "cust-a", "jane ticket": "cust-a"},
  "quote_customer": {"q7": "cust-b"},
  "exclude_quotes": ["q9"],
  "angles": {
    "a2": {"distinctiveness": 0, "note": "competitors make the same claim"},
    "a3": {"proof": [{"text": "61% open the weekly report", "source": "analytics"}], "provability": 2},
    "a4": {"exclude": true, "note": "off-target segment"},
    "a5": {"offer": "New headline in the customer's words", "angle": "Renamed angle"}
  }
}
```

Aliases are case-insensitive and can chain. Keep the file between passes and
add to it rather than starting over.

## Commands

| command | purpose | exit 1 when |
|---|---|---|
| `ingest INPUT [-o sources.jsonl]` | normalize sources | bad input |
| `verify --sources S --quotes Q` | verbatim check | any quote fails |
| `score --sources S --quotes Q --angles A [--corrections C]` | score table | bad input |
| `export ... [--top 5]` | proof-backed offers | nothing passes the gate |
| `weekend ... [--top 5]` | verify, score, export | a quote fails or nothing passes |

All commands except `ingest` accept `--format md|json`, `--strict` and
`-o FILE`. JSON output is one compact line.

## Output template

```
# Offer-ready angles (top 5)

## 1. <headline / offer>
Angle a2: <angle>. Score 100.0, 2 unique buyers.

| quote | customer words (verbatim) | source | link |
|---|---|---|---|
| q5 | "pricing jumped after the first year" | review-12 | https://example.com/r/12 |

Proof:
- Public pricing page with renewal rates

## Blocked by the proof gate
- a3 (<angle>): no proof
```
