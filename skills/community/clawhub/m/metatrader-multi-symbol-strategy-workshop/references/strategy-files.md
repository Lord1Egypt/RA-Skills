# Strategy files

```text
MultiSymbolStrategyWorkshop/
  Strategies/<strategy>.json
  Signals/<entry>.txt
  Levels/<stop-or-target-or-trail>.txt
  Exits/<exit-condition>.txt
```

In the terminal, open **File > Open Data Folder**. On MT5 the strategy goes in `MQL5\Files\MultiSymbolStrategyWorkshop\Strategies`. On MT4 it goes in `MQL4\Files\MultiSymbolStrategyWorkshop\Strategies`. Put `Signals`, `Levels` and `Exits` beside `Strategies` under the same root. Create missing directories. A strategy file's basename is its name. In JSON, reference rule basenames without the directory or extension. Names are case-insensitive. Choose distinct names so a rule does not collide with another strategy's file.

| Key | What to write |
| --- | --- |
| `name` | Match the filename without `.json`. |
| `oppositeSide` | `refuse` leaves the strategy's opposite position alone and skips the entry. `close_and_enter` closes that position first. |
| `size` | Set `mode` to `balance_percent`, `equity_percent` or `money`, with a positive `value`. A percent value of `0.5` is half a percent. Money uses account currency. Size is risk at the stop. |
| `limits` | `maxTrades`, `maxPerSymbol`, `maxOpenRiskPercent`, `maxPerDay`, `maxSpreadPips`, `dailyLossStopPercent`, `stopMinSpreads` and `stopMaxAtr`. Zero disables the corresponding limit. |
| `limits.days`, `limits.from`, `limits.to` | Comma-separated weekday codes from `Mo` through `Su`. Use server-time `HH:MM` for the entry window, or leave both times empty for all day. |
| `setups[]` | Give each setup a unique `name`, `side` (`long` or `short`), `enabled`, `symbols` and one `signal`. Set `stop` to a numeric level file for an armed setup. Use `target: ""` when there is no target. |
| `setups[].trail` | `enabled`, `startAtR`, `level`, `update`, `minStepAtr` and `moveBack`. For an enabled trail, point `level` to a numeric rule. Use `bar_close` or `price` for `update`. |
| `setups[].exits[]` | Each entry has `exit` (the condition's file), `enabled`, `action` and `percent`. Actions are `close_all`, `close_percent_remaining`, `close_percent_original` and `break_even`. Percentage actions take a number greater than 0 and at most 100. |
| `setups[].exitsCheckOn` | `bar_close` checks on the rule's fastest timeframe close. `price` checks on price changes. Indicator fields still read closed bars. |

The [bundled example](../examples/golden-cross/MultiSymbolStrategyWorkshop/Strategies/Workshop%20SMA%20cross.json) has two setups with the same symbol list. Its price rules put the stop and target on the correct side for each setup. Replace the illustrative symbols and risk settings before testing. See the [Workshop guide to stops and exits](https://www.mql5.com/en/blogs/post/784611) for level and action examples.

## Limits the expert refuses

A strategy file that breaks one of these does not load, and the panel says why.

- At most 20 setups per strategy, and at most 300 symbols per setup. A setup lists a symbol once, and no symbol name is empty.
- Setup names are unique within a strategy, ignoring case.
- A percent `size.value` is over 0 and at most 100.
- Every number in `limits` is 0 or more. `limits.days` names at least one day, each once. `limits.from` and `limits.to` are both `HH:MM` or both empty.
- `trail.startAtR` and `trail.minStepAtr` are 0 or more, and an enabled trail names a level file.
- On an MT5 netting account, which holds one position per symbol, `maxPerSymbol` must be 1 and `oppositeSide` must be `refuse`. Hedging accounts and MT4 take any value.

## Write the rule files

- An entry file in `Signals` starts with `marker: bullish` or `marker: bearish`, followed by a true or false expression such as `cross_above(D1.sma50.value, D1.sma200.value)`. The setup's saved `side` determines which way it trades.
- A file in `Levels` gives one price. For a stop two daily ATR below a long entry or above a short entry, write `position.entry - position.side * 2 * D1.atr.value`. A target at twice the initial stop distance is `position.entry + position.side * 2 * position.risk`. A long trailing level can read `position.highest - 3 * H1.atr.value`. Select the corresponding filename in the setup's `stop`, `target` or `trail.level`.
- A file in `Exits` gives true or false. Put `position.profit_r >= 1` in `Exits\Move to break even at 1R.txt` and reference `Move to break even at 1R` with the `break_even` action. Both `Levels` and `Exits` take expressions without a `marker:` line.

## Check in MetaTrader

1. Copy the bundle into the terminal Files directory and keep the chart's Workshop copy Off. Open **Settings > Strategy** and select the new file. Check each setup for a missing rule or unavailable symbol.
2. Press **Copy to tester**. It copies the JSON and rule files to `Common\Files\MultiSymbolStrategyWorkshop`, keeping the four directories. In the Strategy Tester, select the Workshop, a configured symbol, a date range with enough history for every indicator, and an appropriate model. Enter the strategy basename in **Strategy in Common\Files**. The tester reads this copy at startup. Copy it again after editing.
3. Check the Journal and the trades for the intended entry, fill, stop, target, limits and exit. For intrabar stops, trails or exits use a tick-based test. Use MT5 for a multi-traded-symbol test. MT4 tests the selected symbol only, so run each configured symbol separately there and report that limit.
4. On a zero-trade test, check the selected strategy name, exact broker symbols, history for all timeframes and referenced symbols, and any refusal in the Journal before concluding the signal never fired.
