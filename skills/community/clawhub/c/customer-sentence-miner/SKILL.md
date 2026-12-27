---
name: customer-sentence-miner
description: >-
  Use when someone wants to mine customer sentences, voice-of-customer quotes or
  buyer language from sales call transcripts, support tickets, lost-deal notes,
  competitor reviews, surveys, or Reddit, X and forum threads, and turn them
  into proof-backed copy angles or offer angles: "build a quote bank from these
  20 calls", "pull the exact sentences customers use", "what words do buyers
  use for this problem", "score copy angles from these reviews", "run the
  customer-sentence miner this weekend". Runs Quote, Angle, Proof, Offer:
  verbatim sourced quotes, angles scored on unique-buyer frequency, provability
  and competitor distinctiveness, saved calibration corrections, and a gate
  that blocks any claim without proof. Not for writing the sales page, emails
  or ads (use sales-copy), writing post openings (use post-hooks), removing
  AI-sounding patterns from a draft (use straight-prose), or inventing buyer
  personas.
version: 0.1.0
---

# customer-sentence-miner

Buyers have usually already said the line that sells. This skill finds those
lines in real customer material, keeps them word for word with their source,
turns them into angles, and lets only angles with proof become offers. The
output is a sourced quote bank, scored angles, and the top proof-backed offer
angles with each headline next to the quotes and links behind it.

Inspired by Riya (@riyagrowth), slide 2 of "7 systems marketing engineers
build": https://x.com/riyagrowth/status/2136756403494650073. The method is
restated here in our own words.

Open `references/schema.md` for the file formats, the scoring rubric, the
`corrections.json` format and the output template. Open
`evals/trigger-cases.md` only when checking routing.

## Ground rules

- **Exact quotes only, never invented.** A quote is a span copied from a
  source record. Never tidy grammar, fix typos, merge two speakers, or fill a
  gap. If the words are not in the source, the quote does not exist.
- **Every quote is sourced.** Each quote carries its source ID, and the link
  when there is one, plus the customer or speaker ID. No source, no quote.
- **No proof, no claim.** An angle becomes an offer only when there is
  evidence you can show: a metric, a log, a case, a demo, a policy. Proof is
  never a quote alone, and never made up.
- **Count buyers, not sentences.** Frequency is the number of unique customers
  or sources, so one talkative buyer cannot carry an angle.
- **Take the sentences, not the ideas.** Prefer the customer's own phrasing
  over a marketer's summary of it.
- **Customer data stays private.** Use IDs, not names or emails, in outputs
  that will be shared, and quote only what the user is allowed to use.

## Inputs

Ask for the material if it is missing: sales call transcripts, support
tickets, lost-deal notes, competitor or own reviews, survey answers,
interview notes, Reddit, X or forum threads. A weekend run is about 20 calls
or 200 reviews. Also ask for, or note as missing:

- what the product does and who it is for, in one or two lines
- proof the user can show (metrics, case studies, logs, guarantees, policies)
- competitor claims or headlines, to judge distinctiveness

Work only from material the user provides or links. Do not invent sources. If
there is no customer material at all, say so and stop; do not substitute
imagined personas.

## Workflow

Keep model output small: let the script count, verify, score and format, and
read its compact tables instead of re-reading every transcript.

### 1. Ingest and normalize

Save each source as one record with an ID, a customer or speaker ID, a type
and a link. Normalize with the script:

```
python3 scripts/quote_miner.py ingest raw/ -o sources.jsonl
```

It reads JSONL, JSON, CSV and Markdown files, or a folder of them. Give every
record a stable customer ID; when the same buyer shows up in several records,
use the same ID. If a record has no customer ID, it counts as its own buyer.

### 2. Quote

Read the sources and pull sentences where buyers describe the problem, the
cost of it, what they tried, what they feared, or the result they wanted.
Copy each one exactly. Save `quotes.jsonl`, one quote per line:

```
{"quote_id": "q1", "source_id": "call-01", "text": "Setup took our team three weeks", "angle_ids": ["a1"]}
```

Then verify every quote against its source:

```
python3 scripts/quote_miner.py verify --sources sources.jsonl --quotes quotes.jsonl
```

Fix or drop every FAIL. A FAIL means the text was invented, paraphrased,
re-cased or re-punctuated, or cites the wrong source. Whitespace and curly
quote differences are tolerated and labelled; `--strict` requires a
byte-exact match.

### 3. Angle

Group verified quotes by the promise or pain they point to. Name each angle
as a short promise in plain words, and link its quotes. Aim for about 20
candidate angles on a weekend run; fewer is fine when the material is thin.
Save `angles.jsonl` with `angle_id`, `angle`, `quote_ids`, `proof`,
`offer`, `provability` and `distinctiveness`.

### 4. Proof

For each angle, attach evidence the user can show, with where it lives. Rate
provability from 0 to 3 (rubric in `references/schema.md`). A customer quote
shows that people feel the pain; it does not prove the product fixes it. If
an angle has no proof, leave `proof` empty so the gate blocks it, and list
what proof would be needed.

### 5. Score and calibrate

Rate distinctiveness from 0 to 3 against competitor claims. Then score:

```
python3 scripts/quote_miner.py score --sources sources.jsonl --quotes quotes.jsonl --angles angles.jsonl --corrections corrections.json
```

The score combines unique-buyer frequency (40%), provability (30%) and
distinctiveness (30%). The first pass often overweights one chatty customer
or mislabels a buyer, so review the table and save corrections in
`corrections.json`: merge IDs that are the same buyer, reassign a quote's
buyer, exclude a bad quote, adjust a rating, add proof, or exclude an angle.
Re-run with the file. Keep `corrections.json` for the next pass.

### 6. Offer and export

Write each surviving angle's offer as a headline or ask in the customer's
words, backed by its receipts. Then export the top five that pass the gate:

```
python3 scripts/quote_miner.py export --sources sources.jsonl --quotes quotes.jsonl --angles angles.jsonl --top 5
```

`weekend` runs verify, score and export in one pass. Show the result as the
quote bank beside the headline it produced, with each source link, and list
blocked angles with the reason. Exit code 1 means a quote failed verification
or nothing passed the gate; fix that before handing anything over.

## Output

1. **Quote bank:** verified quotes with quote ID, source ID, customer ID, link.
2. **Scored angles:** rank, angle, unique buyers, verified quotes, provability,
   distinctiveness, score, gate result.
3. **Top proof-backed offers:** each headline with its verbatim quotes, links
   and proof.
4. **Blocked angles:** why each failed, and what proof would unblock it.
5. **Corrections saved:** what changed in `corrections.json` and why.

## Handoffs

- Writing the sales page, landing page, emails or ads from the kept angles:
  [arm-pz/sales-copy](https://github.com/arm-pz/sales-copy). Pass the verbatim
  quotes and proof; sales-copy uses supplied quotes word for word.
- Turning a kept angle into the opening line of a post or thread:
  [arm-pz/post-hooks](https://github.com/arm-pz/post-hooks).
- Cleaning AI-sounding patterns from copy that was drafted from the angles:
  [arm-pz/straight-prose](https://github.com/arm-pz/straight-prose). Never let
  an edit change the words inside a customer quote.
