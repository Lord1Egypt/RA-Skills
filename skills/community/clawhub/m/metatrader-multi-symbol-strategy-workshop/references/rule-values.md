# Closed-bar values and windows

Start with a standard rule such as `H1.rsi.is_oversold` or `M15.sma50.is_above`. The examples below are separate additions, not one strategy. Use the [full rule language reference](https://www.mql5.com/en/blogs/post/779986) for all functions and limits, the [ER, Time, Session, Noise band and Volume Profile reference](https://www.mql5.com/en/blogs/post/783299) for their fields and settings, and the [VWAP reference](https://www.mql5.com/en/blogs/post/783298) for VWAP.

## Values and session anchors

| Value | Example rule |
| --- | --- |
| Efficiency ratio, `er(period).value` | `H1.rsi.is_oversold and H1.er(10).value > 0.3` |
| Time, `time(zone).hhmm` or a time flag | `H1.rsi.is_oversold and H1.time("london").is_between(800,1700)` |
| Session, `session(zone,start,end)` | `M15.rsi.is_oversold and M15.session("london",800,1630).is_open` |
| Noise band, `noise(sessions,zone,start,multiplier)` | `M15.rsi.is_oversold and M15.noise(10,"london",800,1).is_below` |
| Session VWAP, `vwap("session",zone,start).value` | `M15.sma50.is_above and M15.price.value > M15.vwap("session","london",800).value` |
| Session Volume Profile, `vp("session",zone,start).poc` | `M15.sma50.is_above and M15.price.value > M15.vp("session","london",800).poc` |

ER measures directness from 0 to 1, without direction. A flat window has no value. Session exposes `open`, `high`, `low`, `prev_close` and `is_open`; its previous close comes from the preceding observed regular session, excluding after-hours prices. Noise band exposes `upper`, `lower`, `is_above`, `is_below`, `is_break_up` and `is_break_down`. It compares the move from the session open with earlier sessions at the same minute. Missing openings or required minutes leave it unavailable.

Use quoted zone names: `"server"`, `"utc"`, `"new york"`, `"london"`, `"frankfurt"`, `"tokyo"`, `"hong kong"` or `"sydney"`. Named zones follow local daylight saving rules where applicable. A rule's zone selects the clock to read; the terminal's **Broker clock** input identifies the broker's timestamps. Have the user complete the [clock setup](metatrader-setup.md#broker-clock) before relying on named zones.

All these values read completed bars. Time reads the bar's nominal closing instant, not the current wall clock: an M5 bar opened at 16:25 supplies 16:30 when closed. Its numeric fields are `hhmm`, `hour`, `minute` and `weekday`; flags are `is_between(from,to)`, `is_after(hhmm)` and `is_before(hhmm)`. Times are whole valid hhmm numbers. From is included, To excluded; an overnight interval works, and equal endpoints mean all day for Time but are refused for Session.

Session VWAP and Volume Profile reset at the next local session start and use the written timeframe. Calendar and Custom anchors use server time and pick their own bars, so write those without a fixed timeframe. Use explicit fixed timeframes for Session anchors in the scanner; a dot-less Session anchor follows the chart timeframe.

## Numeric windows and bars_ago

`highest(expression,N)`, `lowest(expression,N)`, `sum(expression,N)` and `average(expression,N)` take a numeric expression and a literal whole bar count from 1 to 1000. They return its maximum, minimum, total or arithmetic mean over N closed bars, including the latest. Every sample must exist; a missing value makes the window unavailable.

For example, after a standard RSI condition, `H1.rsi.value > average(H1.rsi.value,5)` compares RSI with its five-bar mean. These numeric pieces read the preceding five bars, excluding the latest closed bar:

```text
bars_ago(highest(H1.rsi.value,5),1)
bars_ago(lowest(H1.rsi.value,5),1)
bars_ago(sum(H1.rsi.value,5),1)
bars_ago(average(H1.rsi.value,5),1)
```

Compare a numeric piece with another number to make a signal or exit condition. Each field shifts on its own timeframe. Write these functions in the text file when the condition cards cannot represent them. The public reference gives the complete nesting, history and missing-data rules.
