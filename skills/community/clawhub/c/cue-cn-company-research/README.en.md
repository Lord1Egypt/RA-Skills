# cn-company-research

**Give it one Chinese company and get a one-page, five-column research note where every row traces back to a source — and the machine gate refuses to let an untraced draft ship.**

**English companion of `README.md` (Chinese primary; the pair is for reading inside the repository — skill-channel pages do not resolve relative links, so this is deliberately not a clickable switch).**

What ships is a **checkable evidence skeleton**, not a verdict: ratings, target prices, buy/sell calls, legal opinions and credit scores all stay `[待人工]` or are refused outright.

## 1. What it does

Given one Chinese entity (A-share, HK-listed, or unlisted), it produces a one-page note with five columns:

| Column | Content | Sourcing rule |
| --- | --- | --- |
| 1 Registry & shareholders | legal name / unified social credit code / incorporation date / registered capital / shareholding structure | every cell anchored |
| 2 Litigation | cause of action / case status / amount band — only what the query actually returns | "not found" when nothing hits; no win-probability calls |
| 3 Business & disclosure | main business / latest disclosure highlights / key dates | anchored |
| 4 Financials & credit | four-period key figures for listed entities; public leads only for unlisted ones | every line sourced |
| 5 Watch list | changes and risk leads, one by one | judgment slots stay `[待人工]` |

To go deeper after the one-pager, follow the scenario table in the repository root README to the specialist skills (quarterly comparison, deep earnings read, DD checklists, and so on).

## 2. The four gates (nothing ships unless all four pass)

Run `python3 scripts/check_profile.py <draft.md> --sources sources.jsonl`; it exits 0 only when all four pass:

1. **Declaration and `[待人工]` in place** — "AI 初稿" and the "does not constitute investment advice" line must appear within 5 lines of the title; any line touching ratings or target prices must carry `[待人工]` on the same line.
2. **Numeric/fact lines carry an anchor** — every prose line with a figure needs 〔anchor: registry page / field name / case number / disclosure section〕; coverage below 95% fails. **Arabic-numeral unit lines and Chinese-numeral unit lines are judged the same way** ("120,000 万元" and "一十二亿元" both need an anchor). The word lists live in `NUM_UNIT_RE` and `CN_NUM_UNIT_RE` in `check_profile.py`; the examples above are not exhaustive. Heading lines, the "not-found and basis" section, and list-lead lines that carry no numeric unit are exempt by design.
3. **Banned-word table** — opinion / rating / target-price / buy / sell word families, legal-opinion wording, and the compliance minimum set; any hit fails.
4. **Source ledger contract** — when `--sources` is given, it verifies each `sources.jsonl` row carries the six contract fields (`id` / `kind` / `ref` / `claim` / `confidence` / `asof`, with `id` shaped like `S<n>` and `asof` as `YYYY-MM-DD`; `S<n>` and `<n>` are both folded to the same integer for matching), and that **the row count covers the number of `[S<n]` references in the body**, each resolvable. **This skill does not re-read the original documents** — that is the human spot-check step.

Self-test and fixtures:

```bash
python3 scripts/check_profile.py --selftest          # 1 good / 5 bad / 3 counterexamples / temp root self-cleaned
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

The data leg always goes through the unified `cue_search` entry (official `cue-data-mcp` is now a migration-compatibility name); this skill's lookups cover the registry, judicial and disclosure domains. When the unified entry cannot answer, mark "not found" instead of switching channels and hoping for a hit.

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

- No ratings, target prices, buy/sell actions, legal opinions or credit scores — those may only appear alongside `[待人工]` or are refused.
- Litigation is **listed, never judged**: cause / status / amount band are copied from public records; win probability and legal consequences are out of scope.
- Public information only (registry, judicial publications, statutory disclosure) — no private data, no guessing at it.
- Missing items are named one by one as "not found" — never substituted with memory, stale values or another company's figures.
- When entity disambiguation is not unique, stop and report the candidates rather than guessing one and continuing.

## 5. Self-check commands

```bash
python3 scripts/check_profile.py --selftest     # 1 good / 5 bad / 3 counterexamples / temp root self-cleaned
bash scripts/fixtures/run_fixtures.sh          # 15 cases, each reported as it runs
```

Both are purely local with no network access; the word lists live in `check_profile.py` and the examples
above are not exhaustive.