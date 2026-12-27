# customer-sentence-miner

A customer-sentence mining agent skill for Claude Code, Cursor and other
coding agents. It reads sales call transcripts, support tickets, lost-deal
notes, competitor reviews, surveys and Reddit, X or forum threads, pulls the
exact sentences buyers use for the problem, and turns them into copy angles
and offer angles. Every quote is checked word for word against its source,
angles are scored on how many unique buyers said them, how well you can prove
them, and how unlike competitors they sound, and an angle with no proof never
becomes a claim.

Install:

```
npx skills add arm-pz/customer-sentence-miner
```

## The pipeline

| Stage | What happens |
|---|---|
| 1. Quote | Exact customer words, each with its source ID, link and customer ID. Never invented or paraphrased. |
| 2. Angle | The promise or pain the quotes point to. |
| 3. Proof | Evidence you can show: metrics, logs, case studies, policies, guarantees. |
| 4. Offer | The headline or ask, in the customer's words, with receipts. |

Rule: no proof, no claim. Exact quotes only.

## Weekend run

Load about 20 calls or 200 reviews, keep exact quotes only, score about 20
angles, and keep the top five proof-backed ones, with the quote bank beside
each headline and the source links.

## Script

`scripts/quote_miner.py` is standard library Python 3 and prints compact
Markdown tables or one-line JSON, so the agent does not have to re-read every
transcript to count, verify or score.

```
python3 scripts/quote_miner.py ingest raw/ -o sources.jsonl
python3 scripts/quote_miner.py verify --sources sources.jsonl --quotes quotes.jsonl
python3 scripts/quote_miner.py score --sources sources.jsonl --quotes quotes.jsonl --angles angles.jsonl --corrections corrections.json
python3 scripts/quote_miner.py export --sources sources.jsonl --quotes quotes.jsonl --angles angles.jsonl --top 5
python3 scripts/quote_miner.py weekend --sources sources.jsonl --quotes quotes.jsonl --angles angles.jsonl --top 5
```

- `ingest` normalizes JSONL, JSON, CSV and Markdown sources, or a folder of them.
- `verify` fails any quote that is not verbatim in its cited source: invented, paraphrased, re-cased or re-punctuated.
- `score` counts unique buyers, not sentences, so one chatty customer cannot carry an angle. Saved `corrections.json` fixes from earlier passes are applied.
- `export` applies the proof gate and lists blocked angles with the reason.
- `weekend` runs verify, score and export together.

Exit code 1 means a quote failed verification or no angle passed the gate.
File formats, the rubric and `corrections.json` are in
`references/schema.md`.

## Ask it things like

- "Here are 20 sales call transcripts. Build a quote bank of the exact sentences customers use."
- "Mine these support tickets and lost-deal notes and score the copy angles."
- "Run the customer-sentence miner this weekend on these 200 competitor reviews."
- "Turn our customer reviews into offer angles, but only ones we can prove."

## Not for

Writing the sales page, emails or ads (use [arm-pz/sales-copy](https://github.com/arm-pz/sales-copy),
which uses supplied quotes word for word), writing post openings (use
[arm-pz/post-hooks](https://github.com/arm-pz/post-hooks)), removing
AI-sounding patterns from a draft (use [arm-pz/straight-prose](https://github.com/arm-pz/straight-prose)),
or inventing buyer personas.

## Credit

Inspired by Riya (@riyagrowth), slide 2, "The customer-sentence miner", from
"7 systems marketing engineers build":
https://x.com/riyagrowth/status/2136756403494650073. The method is restated in
our own words.

## Tests

- `scripts/test_quote_miner.py`: 32 tests pass.
- `check_skill.py`: 0 fail, 0 warn.
- 14 trigger cases in `evals/trigger-cases.md`, reviewed by hand, not run in a live session.

## License

MIT-0. Version 0.1.0.
