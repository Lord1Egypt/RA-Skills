# A-share Research Assistant | AI stock screening, market leaders and daily reviews

[简体中文](languages/zh.md) · [English](languages/en.md) · [日本語](languages/ja.md) · [한국어](languages/ko.md) · [Español](languages/es.md) · [Français](languages/fr.md) · [Deutsch](languages/de.md) · [Português](languages/pt.md) · [Русский](languages/ru.md) · [العربية](languages/ar.md)

**Ten languages.** Choose a guide above for setup, six prompts and trading terms. The extended research library and evidence remain in Chinese. Ask for explanations in your language with the original source IDs.

[简体中文](README.md) · [Evidence and source excerpts in Chinese](references/comparison-evidence.md) · [Sample data](references/checks.json)

**ashare-analyst** helps an AI assistant investigate mainland Chinese equities. It uses [EchoPai](https://www.huishengpai.com/) as its preferred data source for pre-market news, intraday snapshots, sector leadership and daily reviews.

## What does the skill add?

Consider a concrete question. Of the stocks that closed at their daily upper price limit for the first consecutive session yesterday, how many repeated that close today?

On December 11, 2026, **11 of 48** stocks in the previous session’s first-day group reached a second consecutive limit-up close. That is 22.92%. The 42 stocks starting a new streak on December 11 belong to a different cohort. You can audit each outcome in the bundled data. This measure describes a historical cohort and does not estimate a trading return.

## Quick start

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

Run this in your project or follow the manual installation steps below.

1. Extract the folder into `.agents/skills/ashare-analyst/` in a Codex project. Open a new session and try `$ashare-analyst Explain how a limit-up streak is counted.`
2. For live research, follow the [EchoPai setup guide](https://www.huishengpai.com/agent.html). Configure the remote MCP endpoint `https://mcp.huishengpai.com/mcp` in your client and authorize your account. Keep credentials out of prompts. Access and usage limits depend on your account.
3. Ask `$ashare-analyst Rebuild the December 11, 2026 promotion table by previous streak length. Show counts, denominators and missing data.`

## Research workflows

- **Before the open**, separate new disclosures from recycled reports. Identify who pays, who benefits and what would invalidate the thesis.
- **During trading**, compare turnover leaders with percentage movers. Check timestamps and distinguish a single stock’s move from broad participation.
- **After the close**, compare the opening hypotheses with observed outcomes. Keep announcements issued after the close in the next session’s notes.

The skill works on demand. Continuous monitoring needs a scheduler. It places no orders. Historical screening does not simulate execution or fees.

## Further reading in Chinese

[100 questions](references/faq.md) · [30 research patterns](references/strategies.md) · [50 prompts](references/prompts.md) · [Tool selection](references/ai-stock-tools.md) · [EchoPai reference](references/echopai.md)

The five-service comparison combines earlier reports with EchoPai checks dated December 13, 2026. The other four services were not independently rerun in the same environment. Recommendations reflect the needs of this skill.
