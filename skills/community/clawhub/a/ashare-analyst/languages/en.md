# China A-share research assistant

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

Research mainland Chinese equities with EchoPai. Ask in English for an English answer, or specify the output language.

## Installation

Run the command in your project. Authorize the data connection separately for live quotes. Terminology questions work offline.

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## Six prompts to try

### Pre-market research

`$ashare-analyst Which disclosures since the last close changed expectations? Cite the originals and show Beijing time.`

### AI stock screening

`$ashare-analyst Replay the basic trend pullback screen for December 11, 2026. Separate matches, exclusions and unknowns.`

### Intraday snapshot

`$ashare-analyst Compare turnover in my watchlist with sector turnover. Show the quote time and trading status.`

### Market leaders

`$ashare-analyst Did the stock with the longest limit-up streak lead the sector, or did the turnover leader move first? Give counterevidence.`

### Sentiment cycle

`$ashare-analyst Is sentiment weakening? Check yesterday’s limit-up cohort, its size and market breadth.`

### Daily review

`$ashare-analyst Recalculate the share of first-day limit-up stocks that repeated the next day using the bundled sample.`

## Trading terms

| 中文 | English |
|---|---|
| 涨停 | Daily upper price limit |
| 连板 | Consecutive closes at the upper limit |
| 一进二 | First to second limit-up close |
| 炸板 | Price falls away from the upper limit |
| 龙头 | Sector leader |
| 市场广度 | Market breadth |

## Historical example

On December 11, 2026, 11 of the previous session’s 48 first-day limit-up stocks closed at the limit again (22.92%). The 42 new first-day stocks are a separate group.

## Evidence and limits

Snapshots refresh on request. The skill does not trade or send continuous alerts. A historical continuation rate is not a trading win rate. Ask for a translation of Chinese evidence with source IDs intact.

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
