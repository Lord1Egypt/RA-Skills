# Signal files

```text
MTFSignalWorkshop/
  Signals/<signal name>.txt
  <symbol>.json
  <signal set>/<symbol>.json
```

In the terminal, open **File > Open Data Folder**. On MT5 the files go under `MQL5\Files\MTFSignalWorkshop`, on MT4 under `MQL4\Files\MTFSignalWorkshop`. Create missing directories. Every chart of that terminal sees the same signal files; another terminal keeps its own.

## A signal file

```text
# RSI dip while the daily trend is up.
marker: bullish

H4.rsi.is_oversold(30)
and D1.ema200.is_above
```

- `#` lines are comments. Say in one what the signal looks for.
- `marker: bullish` (the default) draws an up arrow, `marker: bearish` a down arrow.
- The rest is the rule, over as many lines as it needs. It is true or false.
- The file name without `.txt` is the signal's name. Charts name signals by their file, so editing the file changes the signal on every chart that runs it, within a few seconds.
- No `position.*` field: those exist only in Multi Symbol Strategy Workshop's levels and exits. A rule cannot name another signal (`rule("name")` is refused).

The first start writes the indicator's default signals into `Signals`. Never overwrite one of them; give a new signal its own name.

## The chart's settings file

Which signals a chart runs is `MTFSignalWorkshop\<symbol>.json`, one per symbol. With the indicator's **Signal set** input filled in, it is `MTFSignalWorkshop\<set>\<symbol>.json`, shared by every chart on that set.

```json
{
  "alerts": {
    "alert": true,
    "sound": false,
    "push": false,
    "email": false
  },
  "rules": [
    {
      "signal": "RSI dip in daily uptrend"
    },
    {
      "signal": "MACD cross down under 200 EMA",
      "alerts": {
        "alert": false,
        "push": true
      }
    }
  ]
}
```

- `alerts` are the defaults for every signal. A rule's own `alerts` overrides only the keys it names. Push and email need the terminal set up for them (Tools, Options, Notifications and Email).
- `"enabled": false` switches a signal off. `"minBars": N` (0 to 500, default 10) sets the bars between two firings of the signal.
- The indicator reloads the file within 2 seconds of a change, unless one of its dialogs is open. A file that does not read is moved aside to `<name>.unreadable-<time>` with an alert, so read it back after writing.

Editing the settings file is optional. Adding the signal with **+ Signal > Load from file** on the panel writes it for the user.

## Check in MetaTrader

1. Attach the indicator to a chart of a symbol the signal is meant for, and add the signal. The panel lists it. A row that says paused names the reason, such as a missing file or a symbol the broker does not offer in `symbol()`.
2. Look for arrows in the history: the indicator marks every firing in the last **Bars of history searched for signals** (1000 by default). The arrow's tooltip lists the parts that held. No arrow at all usually means a misspelled name, a timeframe with no history yet, or an event that never lined up with the other conditions; check the Experts log.
3. Only a firing on the newest closed bar alerts, once.
4. In the Strategy Tester the indicator cannot see the terminal's Files directory. Copy the settings file and its signal files into `%APPDATA%\MetaQuotes\Terminal\Common\Files\MTFSignalWorkshop\` with the same layout, and name the settings file in the **Rules file in Common\Files** input (empty reads `MTFSignalWorkshop\<symbol>.json` there). With no file there the tester shows its own demo signals instead.
