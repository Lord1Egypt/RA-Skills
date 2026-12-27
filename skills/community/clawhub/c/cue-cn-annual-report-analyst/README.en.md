# cn-annual-report-analyst

**Give it one A-share company and an annual-report period, and get an analysis draft where every figure traces back to a source — and the machine gate refuses to let an untraced draft ship.**

**English companion of `README.md` (Chinese primary; the pair is for reading inside the repository — skill-channel pages do not resolve relative links, so this is deliberately not a clickable switch).**

What ships is a **checkable evidence skeleton**, not a verdict: ratings, target prices, buy/sell calls, promised moves and valuation judgments all stay `[待人工]`.

## 1. What it does

Given one A-share issuer and an annual-report period, it produces seven sections:

| Section | Content | Sourcing rule |
| --- | --- | --- |
| 1 Report card | issuer / period / disclosure date / opinion type / auditor | every cell anchored |
| 2 Management discussion | skeletal points from the MD&A chapter | each point sourced |
| 3 Financial overview | revenue / net profit attributable / non-recurring-adjusted / operating cash flow / total assets / net assets, two-year comparison plus change rate | every line sourced |
| 4 Line-item swings | items whose change rate exceeds the threshold (default ±30%, parameterisable) | item name / current / prior / rate / anchor |
| 5 Risk and watch items | qualified-opinion paragraphs, going-concern language, impairment and litigation disclosure | **quote only, never judge** |
| 6 Peer comparison slot | **left empty** (`[待人工]`) | peer figures are out of scope |
| 7 Not-found and basis | every missing item and the basis lines, named one by one | never substituted with estimates |

## 2. The four gates (nothing ships unless all four pass)

Run `python3 scripts/check_report.py <draft.md> --sources sources.jsonl`; it exits 0 only when all four pass:

1. **Declaration and `[待人工]` in place** — "AI 初稿" and the "does not constitute investment advice" line must appear within 5 lines of the title; any line touching ratings or target prices must carry `[待人工]` on the same line.
2. **Numeric lines carry an anchor** — every prose line with a figure needs 〔anchor: section or page〕; coverage below 95% fails. **Arabic-numeral unit lines and Chinese-numeral unit lines are judged the same way** ("120.5 亿元" and "十五点二亿元" both need an anchor). The word lists live in `NUM_UNIT_RE` and `CN_NUM_UNIT_RE` in `check_report.py`; the examples above are not exhaustive. Heading lines, the "not-found and basis" section, and list-lead lines that carry no numeric unit are exempt by design.
3. **Banned-word table** — opinion / rating / target-price / buy / sell word families plus the compliance minimum set; any hit fails.
4. **Source ledger coverage** — when `--sources` is given, it verifies the `sources.jsonl` contract fields, that `asof` is `YYYY-MM-DD`, and that **the row count covers the number of `[S<n]` references in the body**, each resolvable. **This skill does not re-read the original document** — that is the human spot-check step.

Self-test and fixtures:

```bash
python3 scripts/check_report.py --selftest          # 1 good / 5 bad / 3 counterexamples / temp root self-cleaned
bash scripts/fixtures/run_fixtures.sh               # 15 cases, each reported as it runs
```

## 3. First-time Cue setup (three steps, skippable)

The evidence backbone is Cue's three channels: structured lookup (`cue-cli`) plus original-document parsing (omni) plus cross-checking deep research (`cue-research`).
**Installing none of them raises no error** — every step has a degraded path (you supply the material and the agent searches freely); you only lose evidence density and traceability.

1. Register at <https://cuecue.cn> (new accounts get 500 credits at signup and 10 credits daily — server policy governs);
2. Take `CUE_API_KEY` at <https://cuecue.cn/hub/api-key> and store it in local credentials — **never paste it into a chat**; the agent never handles the key;
3. Install the three skills this package's evidence legs use: `cue-cli` / `cue-research` / `cue-omni-reader` (their names are listed in this package's frontmatter optional dependencies, so hosts that load by declaration will see them) — install according to the leg you intend to run: `cue-cli` for structured lookup (the unified entry for data lookup), `cue-omni-reader` for parsing originals alone, `cue-research` added for cross-checking depth. All three ship in Cue's official skill collection (sensedeal); one command, two forms:
   - whole set: `npx skills add sensedeal/cue-skills` (it lists the skills published there; pick what to install);
   - single: `npx skills add sensedeal/cue-skills --skill cue-cli`, swapping the trailing name for `cue-omni-reader` or `cue-research` to install just that one.

   Afterwards check three separate things, because they are not the same fact: **skill installed ≠ credentials configured ≠ channel connected**.
   - installed: list your installed skills again and the names above show up (this only proves the files landed, not that data flows);
   - credentials: the key exists in your local credential facility — **a key being present is not the same as the key being accepted**;
   - connected: the key is sent on a real connection and `tools/list` returns something. Anonymously reaching the directory page only means the directory is reachable.

Configuration pages are pointed at, not restated: data leg <https://cuecue.cn/hub#mcp>, parsing leg <https://cuecue.cn/hub/omni-reader>; key at <https://cuecue.cn/hub/api-key>.

The data leg always goes through the unified `cue_search` entry (official `cue-data-mcp` is now a migration-compatibility name); when the unified entry cannot answer, mark "not found" instead of switching channels and hoping for a hit.

**How the compatibility fallback works** (only when the unified entry explicitly returns "not found" and this skill needs domain-level `tools/list` control; when you take it, note `channel=per-domain compat` in the ledger): fetch the directory anonymously, then connect via the routing address from that directory and discover tools at run time —

```bash
CATALOG="https://cuecue.cn/api/mcp-catalog"
curl -s "$CATALOG" | head -c 2000
# take this group's routing address from the directory, then confirm the tools are present
curl -s -X POST "$ROUTING_URL" \
  -H 'Authorization: Bearer <$CUE_API_KEY>' \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

A `tools/list` response is what makes the channel "connected"; tool names and parameter schemas always come from that response, never from this file.

## 4. Boundaries

- No ratings, target prices, buy/sell actions, promised moves, approval-probability calls or valuation judgments — those may only appear alongside `[待人工]`.
- **No finished peer-comparison figures**: section 6 is a slot left empty by design, not an omission.
- The scope is the **annual report**; interim and quarterly reports belong to sibling skills.
- Figures are copied verbatim from disclosure — never back-derived from ratios, never substituted with estimates or prior-period values.
- When issuer disambiguation is not unique, stop and report the candidates rather than guessing one and continuing.

## 5. Self-check commands

```bash
python3 scripts/check_report.py --selftest     # 1 good / 5 bad / 3 counterexamples / temp root self-cleaned
bash scripts/fixtures/run_fixtures.sh          # 15 cases, each reported as it runs
```

Both are purely local with no network access; the word lists live in `check_report.py` and the examples
above are not exhaustive.
