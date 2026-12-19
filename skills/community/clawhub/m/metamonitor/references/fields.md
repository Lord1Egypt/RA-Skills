# metamonitor: what the fields mean

The same text as the "How to be wrong with this data" section of
https://www.metamonitor.live/llms.txt, written from it.

**Engagement counts arrive after the post, not with it.** There is no reading
at the moment we capture a post. The first reading lands a few hours after
publication (median about two on live data), only for posts still in a cluster
when it came due, and a share of posts never get one. Check
`engagement.measured` and treat false as "we did not look", never as zero. A
consumer that defaults a missing count to 0 will invent a fact and then average
it.

Where readings exist, `engagement.first` is roughly 24h after the post, not at
publication, so it is not a baseline of zero. Comparing raw counts between
posts of different ages mostly measures their ages; use `series` for growth.

**`counted: false`.** A post naming twenty tickers is usually about none of
them, so a model decides what each post is genuinely about, and only those
memberships count. Dropped posts are still returned when you ask, because
seeing what we discarded is how you judge what we kept. Do not sum them in with
the rest.

**`mechanism`.** `coordinated` means the posting pattern looks organised —
one template across many accounts. It is a statement about how the posts were
made, not about whether the subject is real or fake.

**`quality`.** 0 to 100, how noisy the row is — the lower the noisier. Under 40
reads as noise on the board. It folds four judgments the machine already makes:
coherence (share of judged posts on the row's own topic), organic (one minus
the campaign score), interest (the gate's read of whether a reader should
care) and focus (share of posts about one thing). Null means the quality job
has not read the row: the newest half hour, and rows quiet for more than 72
hours before it reached them, about one row in six across a week; never treat
it as zero.

**Theme rows** carry `quality` but never `interest` or `mechanism`: a theme is
several narratives, and those two are judged per narrative. Its quality is the
post-weighted mean of its members'.

**Small narratives.** A row with 8 posts and 5 accounts cleared the minimum bar
and nothing more. Check `posts` and `accounts` before quoting one as evidence
that "the crowd" is doing anything.

**Absence.** We watch a curated set of accounts plus terms we have promoted. A
narrative missing from here means we did not see it, not that it does not
exist.

**Timing.** `captured_at` is when we saw a post; `created_at` is when it was
written. The gap between them is our latency, and it is what makes any
earliness claim checkable. Use `captured_at` when the question is "what could
this system have known, and when".

**Three orderings.** Events and posts pages arrive oldest first (posts take
`?order=newest`); a narrative's `snapshots` arrive newest first. A snapshot's
posts and accounts are the row's live membership at that hour, re-judged each
run, so they fall as well as rise; for what was written in a window, count the
posts endpoint yourself.

**Labels drift.** A theme's label was written from a sample and a running
theme can take on a different conversation while keeping its name. Read a page
of its newest posts before presenting its account count as people talking
about the label's subject.

## Scores

A score is served only while its track record, regraded daily on 2546 graded calls, clears its bar; one that does not is not mentioned here. `odds` is on /v1/narratives, /v1/narratives/{id}, each item of the brief and the check's narrative, and in the MCP tools that read them. A null carries `null_reason` (`row_too_small`, `not_scored_yet`, or `not_live` for a narrative with no post in 72 hours, which is no longer scored), never a zero. None of them is a price forecast. These records are as of 2026-12-16; llms.txt carries the live ones.

`odds`: the chance a narrative's distinct accounts grow 1.5x within 48 hours, as a probability, and beside it `odds_record`, how the same bin did when graded: "said A-B%, C% grew, n=N" means that of the N graded calls the model put between A% and B%, C% grew. Graded walk-forward, each week by a model fitted only on outcomes known before it: Brier 0.1510 against 0.1815 for always saying the base rate, over 1972 calls in 13 weeks. Null with row_too_small under 10 accounts. It is about attention, and is not a forecast of a price.
