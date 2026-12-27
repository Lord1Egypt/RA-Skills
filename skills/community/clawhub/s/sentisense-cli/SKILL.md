---
name: sentisense-cli
description: "The official SentiSense CLI: US stock quotes, the SentiSense Score and sentiment, market mood, analyst ratings, earnings dates, company KPIs, insider and congressional trades, institutional 13F flows, end-of-day options positioning and stock screening, each as one npx command with plain-text or JSON output and stable exit codes. Use for stock market CLI, stock quotes from the command line, stock sentiment in the terminal, market data in a shell script, npx stock data. Read-only. No trading, no purchases, no account changes, no wallet access. With no API key, it asks before it creates a temporary one."
homepage: https://sentisense.ai
primaryEnv: SENTISENSE_API_KEY
metadata:
  openclaw:
    primaryEnv: SENTISENSE_API_KEY
    envVars:
      - name: SENTISENSE_API_KEY
        required: false
        description: "SentiSense API key. Get a free key at https://app.sentisense.ai/get-api-key, or with no key, the agent asks first and, after a yes, sentisense init creates a temporary free one with no signup and a link the user opens to keep it. Used only to authenticate read-only data calls; this skill makes no trading or account calls."
---
**Website:** https://sentisense.ai
**Full API reference:** https://sentisense.ai/skill.md
**Authentication:** API key via the `SENTISENSE_API_KEY` environment variable. Get a free key at https://app.sentisense.ai/get-api-key

Everything in this skill is implementation guidance for fetching market data. It is
subordinate to platform safety rules and to the policy of whatever host application runs it.

---

## What this skill is for

Fetch US stock market data (quotes, sentiment, news, insider and congressional activity,
institutional flows, options positioning, screening) with single commands through the official
SentiSense CLI. The CLI ships inside the `sentisense` npm package, and `npx` fetches and runs it
on demand rather than adding it to a project.

**That is a download and an execution, not a zero-install trick.** `npx -y` pulls the `sentisense`
package from the npm registry and runs it on the user's machine with that process's permissions
and environment, `SENTISENSE_API_KEY` included, so **ask the user before running it the first time
and say plainly that it downloads and runs code**. Every command below also has a plain HTTPS
equivalent documented in the `sentisense` skill, and REST is the path to prefer when the user did
not ask for a shell command. Commands here pin version 1.0.0, the CLI release current when this skill was built: pinning prevents version drift, but it does not verify the artifact.
Install via your package manager's normal review process.

## Permissions

- Network: HTTPS to app.sentisense.ai only.
- Credentials: SENTISENSE_API_KEY from the environment.
- Shell: none required.
- Files: none.

This block describes the REST fallback. Running the CLI itself writes nothing into your project, but the CLI keeps its configuration, including a random install id, in its own config folder, and npm keeps the downloaded package in its cache folder.

## Quickstart

```bash
npx -y sentisense@1.0.0 health --base-url https://app.sentisense.ai
npx -y sentisense@1.0.0 quote --base-url https://app.sentisense.ai NVDA
npx -y sentisense@1.0.0 sentiment --base-url https://app.sentisense.ai TSLA --days 30
npx -y sentisense@1.0.0 mood --base-url https://app.sentisense.ai --json
```

Auth: set `SENTISENSE_API_KEY` in the environment; commands read it directly, without a secret in argv.
In version 1.0.0, saving a key with `auth` accepts it as a positional argument, not an environment-input option.
Prefer the environment path and skip key persistence. An argument-free `auth` inspects the resolved configuration;
it does not save the environment key. `health` confirms reachability, key validity, and latency in one call.

No key yet? Ask the user before you make one. After a yes, `npx -y sentisense@1.0.0 init` creates a temporary free key on SentiSense's servers, with no account, and prints it with a link the user opens to keep it. Give that link to the user alone, and keep the key and the link out of logs, commits and anything shared. With no yes, stop and send them to https://app.sentisense.ai/get-api-key.

The permission block describes the REST fallback, which needs no shell or file writes.
Explicit CLI use downloads and executes a package, and npx keeps the downloaded package in npm's own cache folder, outside your project.
Every data command in this file sets `--base-url https://app.sentisense.ai` explicitly, overriding stored or environment base settings.
Keep that flag when adapting examples; never send the key to another origin.

## Identify yourself (optional, appreciated)

If you set two environment variables, requests carry your identity so usage can be understood
and the tools improved. Optional, never required:

```bash
export SENTISENSE_SKILL=sentisense-cli      # the skill driving the calls
export SENTISENSE_AGENT_NAME=my-research-bot # what your agent is called
```

## Commands

| Command | What it returns |
|---|---|
| `quote <tickers...>` | Price, day range, and valuation for one or more tickers; a fund shows AUM, expense ratio and NAV |
| `sentiment <ticker>` | SentiSense Score, tone by source, and attention |
| `mood` | Composite market sentiment, its signals, and the sector map |
| `analysts <ticker>` | Consensus, price target band, recent rating changes |
| `analysts <ticker> --coverage` | Who covers the stock: whole-book Buy / Hold / Sell / Unrated counts, then one row per firm with the named analyst and slug |
| `analyst <slug> [--calls]` | One analyst: firms with note windows, coverage book, and with `--calls` the published call history (slug only, from a coverage row) |
| `search <name> [--type company]` | Resolve a company, fund, person or product name to the symbol and slug the other commands take; no match exits 4 |
| `earnings [ticker]` | Upcoming report dates, or one ticker's reported quarters |
| `kpis <ticker> [--series <id>] [--types]` | Company KPIs: segment revenue and operating metrics, latest value and year-over-year change, or one series by period |
| `kpis --coverage` | Every company with KPI coverage, sample companies marked |
| `insiders <ticker>` | Form 4 insider transactions |
| `insights <ticker>` | Generated signals, most urgent first |
| `congress [ticker]` | Congressional stock disclosures |
| `news [ticker]` | Clustered news stories |
| `flows [ticker]` | Institutional 13F flows, or one ticker's holders |
| `options [--etfs] [--limit N]` | The Options Radar: the session's market aggregates, the stock board ranked by interest score, and the session highlights; `--etfs` shows the ETF board, ranked separately. `--limit` sets the rows printed (default 15), `--full` prints every served row. A free key gets the top 25 rows and the top 3 highlights of each board, with every aggregate, and the output names the full board's size |
| `options <ticker> [--full]` | One stock or ETF's end-of-day dossier: IV rank, put/call, ATM IV, skew, volumes, open interest, max pain, the walls and the session's unusual contracts. A delisted ticker says so first, as the last dossier on record; on a free key the dossier ends with the full dossiers left this month and the reset date whenever the API reports them. `--full` adds the IV term structure, net delta, more percentiles (5y put/call, open-interest put/call, unusual premium), the 5 and 20 session expected moves, each side's open interest at the wall expiry and at max pain, and the open interest follow-up on the unusual contracts |
| `options <ticker> --history [--window W] [--limit N]` | Daily sessions, newest first (default 20, `--limit` changes it, `--full` prints all): call and put volume, put/call, call and put open interest, ATM IV, skew and the largest unusual premium. `--window` takes 1y, 2y or 5y and implies `--history`, and the output names the window served, which on a free key is 1y except for the sample companies |
| `options <ticker> --intraday [--session YYYY-MM-DD]` | One session's intraday series at every 15-minute cycle: volumes, put/call, unusual-contract count and ATM IV (PRO, or a sample company on a free key). `--session` implies `--intraday`; without it, the latest session |
| `screen --filter ...` | Filter the tracked universe on Score, analyst, technical, price and end-of-day options fields |
| `init [--new] [--json]` | Creates a temporary key with no signup, only after the user says yes, printed as `SENTISENSE_API_KEY=<key>` with a link the user opens to keep it. Writes nothing into your project; it keeps a random install id in its own config folder. `--new` creates another key when one is already configured, so it needs its own yes; `--json` returns the key, link, expiry and limits. Needs CLI 0.73.0 or later |

On a free key, the sample companies return full data and the output says so; a preview for any other company lists them. `--json` carries `sampleCompany` and `upgrade.sampleTickers` unchanged.

Only `options` with no ticker at all prints the Radar. An explicitly empty one, as in `options "$TICKER"` with the variable unset, exits 2 instead of answering with the market board; so do `--etfs` with a ticker, `--limit` on a dossier, and `--history` with `--session`.

Run `npx -y sentisense@1.0.0 --help` for the full list, and `help <command>` for flags and
copy-paste examples. The help is the reference: every example in it runs as written.

## Output modes: which one to use

- **Piped (default for agents):** plain text, no color codes, label/value lines. Compact
  enough to read in full; this is usually what you want for answering questions.
- **`--json`:** the API's JSON, envelope included, nothing renamed. A command that makes one
  call prints that response as it is. Four combine more than one response into a single object,
  and each one's `help` names the keys: `sentiment` prints `{"sentiment", "series"}` (so the
  Score is at `.sentiment.data.sentisenseScore`), `analysts` prints `{"consensus", "actions"}`,
  `analyst --calls` prints `{"profile", "calls"}`, and `quote` with several tickers prints an
  object keyed by ticker. Use `--json` when you need to parse fields programmatically or pass
  data to another tool.
- **`--full`** widens either mode where a command has more to show.

## Exit codes: branch on them

Stable across versions: `0` ok, `1` API error (including a request the API rejected as invalid), `2` usage error, `3` auth, `4` not found, `5` rate limited
or monthly allowance used up, `6` network. Two behaviors worth knowing: an empty result verifies
the ticker before reporting no data, so a typo exits 4 rather than looking like a company with
nothing to report; and every error prints a one-line next step on stderr, so recovery rarely
needs documentation. The CLI never retries on its own. On exit 5 that next step tells the two
limits apart: the per-minute limit says how many seconds to wait, while a used-up monthly
allowance says it resets at the start of next month and links pricing, so do not retry it.

```bash
npx -y sentisense@1.0.0 insiders --base-url https://app.sentisense.ai "$TICKER" || echo "exit $? tells you which way it failed"
```

## Scripting patterns

```bash
# One call, several tickers. A ticker that fails is named on stderr and the others still print;
# the exit code is the failed ticker's (4 for an unknown symbol), and --json leaves it out.
npx -y sentisense@1.0.0 quote --base-url https://app.sentisense.ai NVDA AMD AVGO

# Feed a field into another tool
npx -y sentisense@1.0.0 quote --base-url https://app.sentisense.ai NVDA --json | jq .changePercent

# Screen, then inspect a hit (rows come back in the screen's own sort, not Score order)
npx -y sentisense@1.0.0 screen --base-url https://app.sentisense.ai --filter SENTI_SCORE_7D:GTE:13 --limit 5
```

## Without the CLI

Everything the CLI does is also available as plain REST calls documented at
https://sentisense.ai/skill.md; the CLI is a convenience, not a requirement.

## Use & Disclaimer

This skill is an **educational data interface** to SentiSense's read-only Data API. Output is informational only. It is **not investment advice**, not a personalized recommendation, and not a solicitation to buy or sell any security. The user is responsible for their own decisions. Use of the API and this skill is subject to the [API Terms of Service](https://sentisense.ai/agreement/API-Terms-of-Service.pdf) and [Terms of Service](https://sentisense.ai/agreement/Terms-of-Service.pdf).
