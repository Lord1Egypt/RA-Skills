# Workshop guides

These public guides on the MQL5 blog are the source of truth for the rule language and for Multi Symbol Strategy Workshop. Fetch the guide for each part of the job before writing it. Never guess a field name, a flag, a function or a setting.

| Guide | Read it for |
| --- | --- |
| [Multi Symbol Strategy Workshop: user guide](https://www.mql5.com/en/blogs/post/784612) | Installing and attaching the expert, the panel, every setting, symbols, risk and limits, economic news, turning it on, Activity, rule files on disk, the Strategy Tester, MT4 differences and troubleshooting |
| [Stops, targets, trails and exits](https://www.mql5.com/en/blogs/post/784611) | Everything only Multi Symbol Strategy Workshop adds to the rule language: the `position.*` fields, levels (rules that give a price), exits (rules that give yes or no), one rule for both sides, reading another symbol, refused levels |
| [The starter strategies](https://www.mql5.com/en/blogs/post/784610) | Complete strategies built on known systems, with their entries, stops and exits, to start from or compare against |
| [Update guide: from 2.3 to 2.5](https://www.mql5.com/en/blogs/post/786352) | No new trades around economic news, closing trades before it, exporting news for the Strategy Tester, and the maximum loss settings, with pictures |
| [Update guide: from 1.1 to 2.3](https://www.mql5.com/en/blogs/post/786131) | What changed between versions and what to check before updating, for a user coming from an older version |
| [Rule language reference](https://www.mql5.com/en/blogs/post/779986) | The language every rule uses: names (`<timeframe>.<indicator>.<field>`), settings and flags, comparisons, math, functions such as `cross_above`, `within_bars` and `symbol()`, states and events |
| [Price, EMA, SMA, VWAP, Bollinger Bands, Keltner and Donchian channels](https://www.mql5.com/en/blogs/post/783298) | Every setting, line and flag of those indicators |
| [RSI, MFI, Stochastic, Stochastic RSI, CCI, Williams %R, MACD and the Quad Stochastic](https://www.mql5.com/en/blogs/post/783300) | Every setting, line and flag of those indicators |
| [Supertrend, Parabolic SAR, Ichimoku, ADX, ATR, Volume, OBV and the Volume Profile](https://www.mql5.com/en/blogs/post/783299) | Every setting, line and flag of those indicators |
| [Swings, market structure, the trend vote and the Fibonacci retracement](https://www.mql5.com/en/blogs/post/783301) | Every setting, line and flag of those indicators |
| [Fair value gaps, order blocks, support and resistance, supply and demand](https://www.mql5.com/en/blogs/post/783302) | Every setting, line and flag of those zones |

The rule language reference covers what signals, levels and exits share. The stops, targets, trails and exits guide covers what Multi Symbol Strategy Workshop adds on top: the `position.*` fields work only in its levels and exits, never in an entry signal, and never in Multi Timeframe Signal Workshop or Market Scanner Workshop.

For each indicator a rule reads, open its family's guide and take the exact field name, its settings and their defaults from there.

## Video walkthroughs

- [Multi Symbol Strategy Workshop full tutorial](https://youtu.be/WcCoRuV_80Q) walks through setting up, running and testing a strategy in MetaTrader.
- [Version 1.4 update](https://youtu.be/BXU6I0jd5xE) shows Fixed lots.
- [Version 2.3 update](https://youtu.be/JTwZoYWcICA) shows the daily loss limit that closes trades, the limits all charts share, and testing your own strategy.
- [Version 2.5 update](https://youtu.be/f5j00vi-GfM) shows the news settings around FOMC and the US jobs report, exporting news for the tester, and the starting balance of the maximum loss.
