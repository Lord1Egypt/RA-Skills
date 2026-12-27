---
name: "metatrader-multi-timeframe-signal-workshop"
description: "Builds live-reloaded text signals without MQL coding or compilation. Use with Multi Timeframe Signal Workshop for chart markers and alerts."
---

# Multi Timeframe Signal Workshop signal builder

Covers Market versions 1.13 for MT5 and 1.11 for MT4 (MTF Signal Workshop). Before writing rules, read [Closed-bar values and windows](references/rule-values.md). Have the user set [Broker clock in MetaTrader](references/metatrader-setup.md#broker-clock) when needed.

Multi Timeframe Signal Workshop is a MetaTrader indicator that reads plain-text signal files and marks matching bars or sends alerts. Edit a signal file while the indicator is running and it reloads the rule without MQL coding or compilation. Follow [Getting it into MetaTrader](references/metatrader-setup.md) to install the indicator and load a signal on a chart.

1. Establish whether the user runs MT5 or MT4 and whether the indicator appears under **Navigator > Indicators > Market**. If it is missing, send the user to install it from the MQL5 Market. It is free. The user handles any sign-in. [MT5 edition](https://www.mql5.com/en/market/product/207714), [MT4 edition](https://www.mql5.com/en/market/product/207716).
2. Write down each signal: what it looks for, buy or sell side (the marker), and which timeframes it reads. Decide per signal between `Chart`, which follows the timeframe of the chart it runs on, and fixed timeframes such as `H4`, which mean the same on every chart. Resolve choices that change the result, such as a crossover (an event, true on one bar) versus a condition that stays true. Ask which alert channels the user wants: the Alert window, a sound, push or email.
3. Open the [Multi Timeframe Signal Workshop guide](https://www.mql5.com/en/blogs/post/779985) and the [rule language reference](https://www.mql5.com/en/blogs/post/779986). Use [Workshop guides](references/guides.md) to find the indicator guide of every indicator the rules read. Take every field name, flag and default from them. Then read [Signal files](references/signal-files.md) for paths and formats.
4. Give each signal file a distinct name; the file name is the signal's name. Put the files in place as [Getting it into MetaTrader](references/metatrader-setup.md#put-the-files-in-place) says: write them yourself when you can reach the terminal's data directory, otherwise hand the user every file with its exact name and the save steps. Then the user adds each signal on the panel, as its [Run it](references/metatrader-setup.md#run-it) steps say.
5. Check each rule against the guides: every name exists, every flag's numbers are in the right order, no `position.*` field and no `rule("...")`. Follow the [check steps](references/signal-files.md#check-in-metatrader). If the terminal is not reachable, deliver the files as a draft and identify the remaining checks.

Hand over the files, placement and assumptions, and point the user to the guides they need next: the user guide for the panel, the condition editor and alerts, the rule language reference for changing a rule. Offer the [video walkthroughs](references/guides.md#video-walkthroughs) for building a signal or setting up alerts. State which checks used the actual terminal and which were limited to file review. A marker in the history shows where a rule held; it says nothing about profit.
