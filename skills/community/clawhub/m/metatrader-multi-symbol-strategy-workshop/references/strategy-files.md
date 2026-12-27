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
| `size` | Set `mode` to `balance_percent`, `equity_percent`, `money` or `fixed_lots`, with a positive `value`. A percent value of `0.5` is half a percent. Money uses account currency. In those three modes the size is risk at the stop. In `fixed_lots` the value is the volume of each trade in lots. |
| `limits` | `maxPerSymbol`, `maxPerDay`, `maxSpreadPips`, `stopMinSpreads` and `stopMaxAtr` apply to this strategy. Zero disables the corresponding limit. |
| `limits.maxTrades`, `limits.maxOpenRiskPercent`, `limits.dailyLossStopPercent` | Starting values for the account's own limits, used only the first time the expert starts on an account. See [Account limits](#account-limits). |
| `limits.days`, `limits.from`, `limits.to` | Comma-separated weekday codes from `Mo` through `Su`. Use `HH:MM` in `limits.zone` for the entry window, or leave both times empty for all day. |
| `limits.zone` | Risk tab's **Hours and days in**. Optional, default `server`; accepts `server`, `utc`, `new york`, `london`, `frankfurt`, `tokyo`, `hong kong` or `sydney`. |
| `setups[]` | Give each setup a unique `name`, `side` (`long` or `short`), `enabled`, `symbols` and one `signal`. Set `stop` to a numeric level file. Only a fixed-lot strategy can leave it empty; see [Fixed lots and trades without a stop](#fixed-lots-and-trades-without-a-stop). Use `target: ""` when there is no target. |
| `setups[].trail` | `enabled`, `startAtR`, `level`, `update`, `minStepAtr` and `moveBack`. For an enabled trail, point `level` to a numeric rule. Use `bar_close` or `price` for `update`. |
| `setups[].exits[]` | Each entry has `exit` (the condition's file), `enabled`, `action` and `percent`. Actions are `close_all`, `close_percent_remaining`, `close_percent_original` and `break_even`. Percentage actions take a number greater than 0 and at most 100. |
| `setups[].exitsCheckOn` | `bar_close` checks on the rule's fastest timeframe close. `price` checks on price changes. Indicator fields still read closed bars. |

The [bundled example](../examples/golden-cross/MultiSymbolStrategyWorkshop/Strategies/Workshop%20SMA%20cross.json) has two setups with the same symbol list. Its price rules put the stop and target on the correct side for each setup. Replace the illustrative symbols and risk settings before testing. See the [Workshop guide to stops and exits](https://www.mql5.com/en/blogs/post/784611) for level and action examples.

## Account limits

The **Account** and **Margin** tabs in **Settings**, and the **News** tab on MT5, are saved for the trading account, not in the strategy file. Every copy of the expert on that account in the same terminal shares them. The user sets them on the panel.

- **Max open trades** and **Max open risk %** count the trades of every copy on the account.
- **Daily loss**, **Maximum drawdown**, **Trades today**, **Open lots** and **Daily profit target** are off by default. When one is reached, the expert closes every position on the account, including other programs' trades and trades opened by hand, and every copy stops opening trades. Daily limits lift the next trading day. **Maximum drawdown** holds until the user presses **Reset maximum loss**.
- **Soft stop out %** on the Margin tab closes positions on the account, whichever program opened them, until the margin level recovers.

The first copy that starts on an account fills **Max open trades**, **Max open risk %** and **Daily loss** from the strategy's `maxTrades`, `maxOpenRiskPercent` and `dailyLossStopPercent`. A `dailyLossStopPercent` of 0 leaves **Daily loss** off. After that, the account's values apply and editing those three keys changes nothing on that account. Have the user check the Account tab whenever a strategy depends on one of them. Keep `dailyLossStopPercent` at 0 unless the user wants a limit that closes every position on the account.

### What Maximum drawdown counts from

These settings show once **Maximum drawdown** is on. The examples use a 10,000 account that may lose 1,000.

| Setting | What to choose |
| --- | --- |
| **Drawdown mode** | **Static** counts from the starting balance and closes at 9,000. **Trailing** counts from the highest equity, so after 12,000 it closes at 11,000. **Trailing up to a limit** does the same until equity reaches **Stop trailing at**; with 11,000 there, the closing amount stays at 10,000 from then on. |
| **Starting balance** | The balance the account started with. It defaults to the balance when the limits first ran, which is wrong when the account had already won or lost money by then. **Use** fills in the first deposit from the account history; on MT4 the **Account History** tab must show all history first. |
| **Highest equity so far** | For the trailing modes, the highest equity the account reached, when that was before the limits were turned on. |
| **Stop trailing at** | For **Trailing up to a limit**, an account equity or a percent above the starting balance. |

Have the user read the note under these settings. It names the amount where the account closes. An update does not correct a starting balance that was saved wrong, so a user who had **Maximum drawdown** on before 2.5 should check it.

The expert checks these limits about once a second while it runs, so a fast move or a gap can take a loss past the limit. See the [user guide](https://www.mql5.com/en/blogs/post/784612) for every setting and a prop firm example.

## Economic news (MT5)

On MT5 the **News** tab in **Settings** keeps the account out of economic news. MetaTrader 4 has no economic calendar, so the tab is missing there. The rows belong to the trading account, not to a strategy file, and there is no strategy key or rule field for news. Give the user the values for each row and have them press **Add news** on the panel. The tab starts empty and holds up to 20 rows.

| Setting | Default | What it does |
| --- | --- | --- |
| **Currency** | USD | Whose news the row is about. Use one row per currency. |
| **Impact** | High only | High only, medium and higher, or low and higher. |
| **News** | Every event | All of the currency's events at that impact, or one of them. **FOMC**, **NFP** and **CPI** cover every event of that kind, and the rest are single events. The list holds only what the currency has. |
| **No new trades, minutes before** | 30 | No entry this long before the event, 0 for off. |
| **No new trades, minutes after** | 30 | No entry this long after it, 0 for off. |
| **Close trades, minutes before (0: off)** | 0 | Closes open trades on the covered symbols this long before the event. It cannot be longer than **No new trades, minutes before**. |
| **Symbols** | With the news currency | Symbols made of the row's currency, such as EURUSD for USD, or all symbols, or the names the user lists as Market Watch shows them. |

- A row blocks entries for every copy on the account, but each copy closes only its own trades. Manual trades and other programs' trades stay open.
- With **Close trades, minutes before** at 0, trades that are already open stay open through the news.
- The times come from the terminal's calendar and can be wrong. Tell the user to check the time of a release that matters and leave more minutes around it.
- While the calendar or the [broker clock](metatrader-setup.md#broker-clock) is unknown, covered symbols take no new trades and nothing is closed before news. The panel's **News** line says why.

The Strategy Tester has no calendar. Before testing on an account with news rows, have the user open **Settings > News** on the chart, press **Export news for the tester**, enter dates that cover the whole test and a day on each side, and press **Export**. A new export replaces the last one. Where the file has no answer, covered symbols take no new trades.

## Fixed lots and trades without a stop

For a fixed volume, write the size as:

```json
{
  "size": {
    "mode": "fixed_lots",
    "value": 0.12
  }
}
```

A fixed-lot setup can open without a stop. Set its `stop` to `""` and `limits.maxOpenRiskPercent` to 0, and have the user check that **Max open risk %** on the Account tab is 0 too. With a cap above 0 the setup is refused. That cap covers the whole account, so setting it to 0 removes it for every strategy there. A trade without an initial stop has no R, so do not use `position.risk`, `position.profit_r` or a trail with `startAtR` above 0. The risk modes always need a stop.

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

## Entry-hours zone and daily clock exits

On **Settings > Risk**, **Hours and days in** saves `limits.zone`. It defaults to `server`, also when omitted from an older file. For London entry hours, use `"zone": "london"`, `"from": "08:00"` and `"to": "17:00"` inside `limits`. Weekdays in `days` use the same zone. From is included and To excluded. This gates new entries; it does not close trades when the window ends. New trades per day still uses server days. The Account tab's daily limits roll over at its **Day starts at server hour**. Named zones need a known [Broker clock](metatrader-setup.md#broker-clock).

After a standard entry such as the bundled moving average cross, close every trade at 16:30 London by writing `Exits\London daily close.txt`:

```text
M5.time("london").hhmm >= 1630
```

Add it to each setup whose trades should close then. Merge this fragment into each existing setup, keeping any other exits required by the user:

```json
{
  "exits": [
    {
      "exit": "London daily close",
      "enabled": true,
      "action": "close_all",
      "percent": 0
    }
  ],
  "exitsCheckOn": "bar_close"
}
```

The panel equivalent is **Exits > Add exit**, load London daily close, action **Close all**, and **Check > When the bar closes**. Use this check for Time, Session, Noise band and Session-anchored VWAP or Volume Profile. `price` (**As price moves**) cannot turn their completed-bar values into a live clock. The M5 bar opened at 16:25 supplies 16:30 at its close.

For a simple daily close-all comparison in this exact form, the deadline stays due from the trade's entry date. If a closure leaves no quote at the deadline, it alerts once and closes on the first subsequent tradable quote, even after midnight, without waiting for another bar close. Keep the expert running with trading enabled. This fallback requires an intraday timeframe no longer than H1 that divides the hour, with the time aligned to its bar boundary; adding another condition or using another action does not qualify. A weekly session table cannot predict holiday closures. See the [complete exit reference](https://www.mql5.com/en/blogs/post/784611) for the limits and troubleshooting.

## Check in MetaTrader

1. Copy the bundle into the terminal Files directory and keep the chart's Workshop copy Off. Open **Settings > Strategy** and select the new file. Check each setup for a missing rule or unavailable symbol.
2. Leave the expert on the chart. It copies the account's strategies, their rules, the Account tab's settings and the news rows to the tester within about 2 seconds of a change. Edit the files in the terminal's Files directory, never the tester's copy, which the expert overwrites.
3. In the Strategy Tester, select the Workshop, a configured symbol, a date range with enough history for every indicator, and an appropriate model. On the **Inputs** tab:
   - **Strategy name, or AccountId/Strategy name (empty: none)**: type the account number, a slash and the strategy's name, such as `12345678/Workshop SMA cross`. A name alone runs only a strategy saved in `Common\Files\MultiSymbolStrategyWorkshop\Strategies`. Empty runs no strategy.
   - **Starter strategy on the tested symbol**: leave it at **None**. A test with both a name and a starter stops.
   - **Open at the start**: set it to **Off**. The default, **Long**, opens an extra trade that is not part of the strategy and counts in the results.
4. If the account has news rows, [export the news](#economic-news-mt5) for the test's dates first. Then start the test. It reads its files at the start, so run it again after an edit. The strategy trades under the account's caps, loss limits and news rows.
5. Check the Journal and the trades for the intended entry, fill, stop, target, limits and exit. For intrabar stops, trails or exits use a tick-based test. Use MT5 for a multi-traded-symbol test. MT4 tests the selected symbol only, so run each configured symbol separately there and report that limit.
6. On a zero-trade test, check the Journal's first lines, which name the strategy being tested and what opens at the start. Then check the exact broker symbols, the Account tab's limits, the panel's News line, history for all timeframes and referenced symbols, and any refusal in the Journal before concluding the signal never fired.
