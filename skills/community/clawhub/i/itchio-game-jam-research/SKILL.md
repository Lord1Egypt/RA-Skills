---
name: itchio-game-jam-research
description: Find public itch.io game jams, review event dates and host rules, browse published submissions, and summarize visible results through Crawlora. Use for jam discovery and outcome research, not joining, voting, submitting, downloads, or account actions.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# itch.io game-jam research

Research public game-jam events and their published submission metadata. Use
the Crawlora API only; do not fetch itch.io pages directly or call account,
purchase, download, creator-administration, or voting flows.

## Find jams and inspect a selected event

1. Start with `/itchio/jams/calendar` for the source's current public calendar
   window, or `/itchio/jams/options` followed by `/itchio/jams/browse` for
   native timing, voting, featured, and participation filters. Copy paths and
   sort values from `jams/options`; do not translate labels into guessed query
   parameters. The `/jams` landing grid only has its first page.
2. Pass the exact `url` from a calendar or browse result to
   `/itchio/jams/overview`. Keep the source date strings, host credits, and
   status text. Do not calculate phases, deadlines, or countdowns.
3. Use `/itchio/jams/entries` only when the public jam exposes submissions.
   The response is a timestamped snapshot of the published document and has
   no server-side page, filter, or sort parameters. It is not a permanent
   archive. Submissions can be hidden before the deadline; an absent list does
   not establish that no games were submitted.
4. If results are published, call `/itchio/jams/results/options` with the jam's
   root `/results` path. Then follow one of its returned criterion paths with
   `/itchio/jams/results`. Criteria are defined separately by each host; do
   not guess a label or criterion slug. Follow returned pagination instead of
   assuming a fixed result count.
5. Use `/itchio/jams/submission` only for a particular public submission the
   user selected. Pass the relative `/jam/.../rate/...` path from
   `jam_games[].url` or the path component of a results `submission_url`; do
   not construct it from an ID in another namespace.

## Interpret and present results

- The calendar is a source-selected window, not an exhaustive history.
  `joined` and display counts are source snapshots, not unique people or
  evidence of participant activity. Browse and results pages may have native
  pagination; follow returned paths and do not infer that the first page is the
  full set.
- Preserve ties, host-set ranking criteria, rank text, and score strings,
  including `n/a`. Do not recompute rankings or infer game quality from
  scores. itch.io's [game-jam documentation](https://itch.io/docs/creators/game-jams)
  cautions that public voting can favor entrants with larger social audiences.
- A jam may have manual rankings, hidden results, no results page, or an
  unpublished criterion. Report only the visible source state; missing results
  are not a zero score.
- Return short titles, URLs, dates, criteria, and concise metadata. For a
  specific game, include public creator credits when relevant. Do not reproduce
  game descriptions or entry text, or collect creator names into contact lists.
  Do not expose individual votes, comments, judge feedback, private custom
  fields, account details, or any data used to identify or contact people.
- Follow itch.io's [Terms of Service](https://itch.io/docs/legal/terms).
  Never join a jam, submit or rate an entry, download a game, or conduct
  creator outreach through this workflow.

## Examples

```sh
scripts/crawlora.sh /itchio/jams/calendar \
  | jq '.data.jams[] | {title, url, start_date, end_date, voting_end_date, joined, featured}'
scripts/crawlora.sh /itchio/jams/options \
  | jq '.data | {path, groups, sorts, links}'
# Copy a native path and sort from the options response; do not guess filters.
scripts/crawlora.sh /itchio/jams/browse path="<native path from options>" page=1 \
  | jq '.data | {page, num_items, items: [.items[] | {title, url, hosted_by_text, timing_text, dates, stats, ranked, featured}], pagination}'
scripts/crawlora.sh /itchio/jams/overview path="/jam/<slug from calendar or browse>" \
  | jq '.data | {title, url, start_date, end_date, voting_end_date, hosting_text, status_text, stats, navigation}'
scripts/crawlora.sh /itchio/jams/entries path="/jam/<slug>/entries" \
  | jq '.data | {path, generated_on, entries: [.jam_games[] | {submission_path: .url, submitted_at: .created_at, title: .game.title, project_url: .game.url, platforms: .game.platforms}]}'
scripts/crawlora.sh /itchio/jams/results/options path="/jam/<slug>/results" \
  | jq '.data | {title, criteria: [.criteria[] | {label, path, selected}]}'
scripts/crawlora.sh /itchio/jams/results path="<criterion path from results/options>" page=1 \
  | jq '.data | {title, page, num_items, items: [.items[:5][] | {title, url, submission_url, rank, ranking_text, scores}], pagination}'
scripts/crawlora.sh /itchio/jams/submission path="/jam/<slug>/rate/<project-id>" \
  | jq '.data | {jam_title, title, project_url, submitted_by_text, creators, results_available, ranking_text, scores}'
```

Use a small `jq` projection for every response. Do not print an unfiltered
payload or treat the current page as the full set when the source provides
another page.
