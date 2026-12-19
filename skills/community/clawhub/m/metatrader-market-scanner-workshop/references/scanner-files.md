# Scanner files

```text
MarketScannerWorkshop/
  Buckets/<bucket name>.json
  Signals/<signal name>.txt
  settings.json
```

In the terminal, open **File > Open Data Folder**. On MT5 the files go under `MQL5\Files\MarketScannerWorkshop`, on MT4 under `MQL4\Files\MarketScannerWorkshop`. Create missing directories. The scanner reads only its own `Signals` directory, never Multi Timeframe Signal Workshop's: copy a signal file across to use it in both.

## A bucket file

```json
{
  "name": "Dip buys",
  "symbols": [
    "EURUSD",
    "GBPUSD",
    "XAUUSD"
  ],
  "signals": [
    {
      "signal": "H4 RSI under 30"
    },
    {
      "signal": "H4 RSI pullback in daily uptrend"
    }
  ]
}
```

- `name` is the bucket's name. The file's name wins when the two differ, so keep them the same. Bucket names are unique ignoring case.
- `symbols` is the list of symbols it scans, in the broker's exact names. A name the broker does not have is skipped without a message. The scanner adds the bucket's symbols to Market Watch by itself, since the terminal loads history only for symbols there. Over 100 symbols MetaTrader may slow down; say so when a bucket goes past that.
- `signals` names signal files in `Signals` without `.txt`, at most 20.

## A signal file

```text
# H4 RSI dip while the daily trend is up.
marker: bullish

H4.rsi.value < 30
and D1.ema200.is_above
```

- `#` lines are comments. `marker: bullish` shows an up arrow in the list, `marker: bearish` a down arrow. The rest is the rule, true or false, over as many lines as it needs.
- Every timeframe is fixed. A rule that reads `Chart`, or names no timeframe at all, never runs. Calendar and Custom VWAP and Volume Profile anchors take no timeframe, so pair them with a piece that has one: `H1.price.value > vwap("daily").value`. Session anchors use the written fixed timeframe; see [Closed-bar values and windows](rule-values.md).
- `symbol("NAME", piece)` reads that piece on one fixed symbol for every row, such as an index filter: `symbol("US500", D1.price.value > D1.sma200.value) and H1.rsi.is_oversold`. Use the broker's name in quotes.
- No `position.*` field: those exist only in Multi Symbol Strategy Workshop's levels and exits.

The first start writes ready-made signals and an example bucket. Never overwrite one of them; give a new file its own name.

## Alerts

The channels are in `settings.json` and on the scanner's **Settings** dialog: the Alert window, a sound, push and email. Push and email need the terminal set up for them (Tools, Options, Notifications and Email). Tell the user to set them in the dialog rather than editing `settings.json`. An alert goes out when a signal starts firing on a newly closed bar.

## Check in MetaTrader

1. With the scanner on a spare chart, its dialogs closed, it reads new and changed files within 2 seconds. The bucket appears in the bucket dropdown. A file that does not read is listed there too; picking it shows the reason in the status line.
2. Open the bucket with **Edit**: a signal whose file is missing is marked there.
3. The status line counts ready, loading and failed symbols. A symbol stays loading while the terminal has too little history for it; opening that symbol's chart on the signal's timeframes makes the terminal fetch it.
4. Each signal is checked when the fastest timeframe it reads closes a bar, so an H4 signal updates every four hours. An empty list right after setup may just mean nothing fires now; check one symbol's chart by eye.
5. In the Strategy Tester the scanner cannot see the terminal's Files directory. Copy `Buckets` and `Signals` into `%APPDATA%\MetaQuotes\Terminal\Common\Files\MarketScannerWorkshop\` with the same layout, and type the bucket's name in the **Bucket in Common\Files** input. Use 1 minute OHLC or Every tick on MT5. The MT4 tester reads only the tested symbol.
