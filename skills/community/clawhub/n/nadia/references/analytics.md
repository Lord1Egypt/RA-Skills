# The numbers

How a video, a post or an account is doing. Everything here is read-only:
nothing is sent, no yes is needed.

Pick the channel first (`channelList`); several accounts and none
named: ask, or answer for each.

## Which tool for which question

| The question | The tool |
|---|---|
| "How did my last video do?", "which videos work best?" | `videoPerformance` with the channel: the videos of a TikTok, Instagram or YouTube channel, or the posts of Threads, a Facebook Page or Bluesky, newest first (`limit` 1 to 100, `videoId` for one). It answers `collected: false` with the reason when nothing was read yet. |
| "How many views a day?", "which day did best?", "how did my break go?" | `viewsPerDay` with the channel, `from`, `to` (30 days by default, 366 at most) and `tz`, the workspace's time zone, so that the days are the user's days. |
| "How many followers?", "my reach this month?" | `channelAnalytics` with the channel and `days` (30 by default): what the platform gives, as Nadia last read it (`readAt` says when). `postId` for one published post, `series: true` for the day-by-day points. |
| "Show me the curve", raw series | `analyticsHistory` with the channel and `kind`: `account` or `video` (`videoId` for one), `from`, `to`. |
| "My year", the recap | `wrapped` with `year` (the current one when left out): totals and cards of every connected account. Not in the Claude apps nor ChatGPT. |
| The posts of one content across networks, with their figures | `publicationsList`. Not in the Claude apps nor ChatGPT. |

## How to say it

- Lead with the answer in one sentence, then the figures in a short table.
  Dates in the user's local time.
- Compare like with like: two videos at the same age, a week with the week
  before. Nadia reads each video every 2 hours during its first 7 days,
  then once a day until it is a month old, every 3 days until three months,
  then once a week: `videoPerformance` compares videos at the same age.
- Each network gives its own figures (YouTube: views, likes and comments
  only). A figure a network does not give is absent, not zero: say "not
  given by the network".
- `channelAnalytics` gives each metric's last value and its sum over the
  days asked, not its change: work a change out from the series
  (`series: true`).
- YouTube's views of the last two or three days arrive late: say so before
  calling a recent day weak.
- An X post is read a few times only: its readings are in
  `analyticsHistory`, not in `videoPerformance`.
- Never invent a figure or round one into a claim the data does not carry.
  A channel just connected has little history: say from when Nadia reads it.
