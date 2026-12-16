# Workshop guides

These public guides on the MQL5 blog are the source of truth for the rule language and for Multi Timeframe Signal Workshop. Fetch the guide for each part of the job before writing it. Never guess a field name, a flag, a function or a setting.

| Guide | Read it for |
| --- | --- |
| [Multi Timeframe Signal Workshop: user guide](https://www.mql5.com/en/blogs/post/779985) | Installing and attaching the indicator, the panel, the condition editor, groups, alerts, signal files, signal sets, the Strategy Tester |
| [Rule language reference](https://www.mql5.com/en/blogs/post/779986) | The language every rule uses: names (`<timeframe>.<indicator>.<field>`), `Chart` and fixed timeframes, settings and flags, comparisons, math, functions such as `cross_above`, `within_bars`, `bars_ago` and `symbol()`, states and events |
| [Price, EMA, SMA, VWAP, Bollinger Bands, Keltner and Donchian channels](https://www.mql5.com/en/blogs/post/783298) | Every setting, line and flag of those indicators |
| [RSI, MFI, Stochastic, Stochastic RSI, CCI, Williams %R, MACD and the Quad Stochastic](https://www.mql5.com/en/blogs/post/783300) | Every setting, line and flag of those indicators |
| [Supertrend, Parabolic SAR, Ichimoku, ADX, ATR, Volume, OBV and the Volume Profile](https://www.mql5.com/en/blogs/post/783299) | Every setting, line and flag of those indicators |
| [Swings, market structure, the trend vote and the Fibonacci retracement](https://www.mql5.com/en/blogs/post/783301) | Every setting, line and flag of those indicators |
| [Fair value gaps, order blocks, support and resistance, supply and demand](https://www.mql5.com/en/blogs/post/783302) | Every setting, line and flag of those zones |

For each indicator a rule reads, open its family's guide and take the exact field name, its settings and their defaults from there.

The same signal files also run in Market Scanner Workshop, which scans many symbols at once, as long as every timeframe in them is fixed (no `Chart`), and as entry signals in Multi Symbol Strategy Workshop, which trades them.

## Video walkthroughs

- [Multi Timeframe Signal Workshop full tutorial](https://youtu.be/ZDXKUbAn4cI) shows chart markers, the condition editor, groups, alerts and signal files.
- [How to create custom indicator alerts](https://youtu.be/i5lHA5d0JRE) walks through setting up alerts in MetaTrader.
