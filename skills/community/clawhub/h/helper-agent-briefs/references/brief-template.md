# Brief template, progress lines and result schema

## The brief

```text
GOAL
<What to achieve in one or two sentences, and what it is for.>

THE OWNER'S WORDS
<The request quoted exactly, plus any later corrections, each with where it was said.>

CONTEXT
<Every fact, link, file path, record ID and earlier decision the job needs, written in full.>
<What has been tried already and how it failed. Known fixes.>
<Which of these are confirmed and which are still guesses.>
<Standing rules for this kind of work: language and spelling, audience, approval limits, what never changes.>
<Shared services and their load rule, e.g. one request at a time.>

YOUR SLICE
<The items or stage this helper owns. Other helpers work in parallel on other slices.
Never touch their files, branches or records.>
Work in: <your own folder, worktree or branch>

OUTCOMES (each needs its check to pass)
1. <Outcome>. Check: <how you prove it>.
2. <Outcome>. Check: <how you prove it>.

SAVE AS YOU GO
After each item, append one JSON line to <progress file> (format below).
If you were restarted, read that file first. The first unfinished item may be half done, so look
for anything already created before creating it again.

RETURN
<The exact shape: file path, table columns, or the JSON schema below.>
List anything unfinished and why. Every claim carries its evidence.

DO NOT
<Only the hard limits: no sending, no spending, no deleting, nothing outside <folder>.>
```

## Progress line

One line per finished item, written straight after finishing it, keyed by a stable ID so a restart can work out what is left.

```json
{"id": "page-14", "status": "done", "evidence": "https://example.com/page-14 returns 200, new heading visible", "notes": ""}
{"id": "page-15", "status": "failed", "evidence": "", "notes": "form rejected the postcode field, see screenshot shots/page-15.png"}
```

The parent works out the remaining items as the full list minus every `done` ID.

## Result schema

Use something like this when the parent will merge or process results in code.

```json
{
  "slice": "pages 11-20",
  "outcomes": [
    {"outcome": "Each page has the new heading", "status": "done", "evidence": ["path or link or command output"]},
    {"outcome": "Each page passes the link check", "status": "partial", "evidence": ["link-check.txt"], "open": "2 pages time out, see notes"}
  ],
  "files_changed": ["..."],
  "unfinished": [{"item": "page-15", "reason": "form rejects postcode", "next_step": "needs a valid test address"}],
  "assumptions": ["..."]
}
```

## Finisher brief for a cut-off helper

Before starting it, save everything the first helper made (files, notes, a branch, its last messages) and read the live state (the progress file, `git log` and `git status` in its worktree, the deploy list, the live target). A cut-off helper has often already finished more than its last message suggests, so the finisher gets only what is left.

```text
<Original brief, unchanged.>

WHERE IT GOT TO
A previous helper worked on this and stopped at <time> because <reason, if known>.
Done and verified: <items, with evidence>.
Possibly half done: <item>. Check <where> before redoing it.
Left to do: <items>.
Its files are in <folder>. Carry on from them. Keep its choices unless they are wrong, and say why if you change one.
```
