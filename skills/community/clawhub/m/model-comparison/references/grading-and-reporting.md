# Grading and reporting

## Before reading any submission

- Write the expected answer for each task from the source. For numbers, compute them. For code, write or obtain a hidden test suite the models never see.
- Check the grader. Run the hidden tests against a known-broken version (they must fail) and a known-correct one (they must pass). A test that both fail or both pass measures nothing.
- Write down what each task measures. A task that warns about every trap measures careful execution. It does not measure discovery, and the report must say so.

## Blind labels

1. For each task, assign the routes to A and B at random.
2. Write the key (task, label, route) to a file before grading starts.
3. Copy outputs into a grading folder under their labels only. Strip anything that reveals the route (model names in comments, signature lines, file metadata).
4. Grade every task. Then unblind from the key.
5. If the judge could tell the routes apart anyway, or shares a model family with one side, record that next to the verdict.

## Scoring sheet

One row per task per route.

```text
task | label | route | correct (pass/fail + reason) | functional (pass/fail) |
look (1-5, rendered and viewed) | serious failure? | revisions needed |
senior takeover? | usage record checked | notes
```

- Keep correctness, function and look as separate columns. One strong dimension shouldn't hide a failed one.
- Mark a serious failure (an invented fact, a wrong figure that would reach a customer, a security hole) on its own, whatever the other scores.
- For creative work, a useful extra column is "how many more rounds before this is usable". It shows the real gap between two drafts better than a mark out of ten.
- For visual work, take screenshots at phone and desktop sizes and look at the images. Markup checks miss overlaps, clipping and colliding text.

## When both sides fail the same case

Re-read the spec and re-derive the answer. Two independent routes failing identically usually means the expected answer was wrong. Correct it, rescore both, and list the correction in the report.

## Report layout

1. Verdict per kind of work, in one line each. Which route won, by how much, and whether the gap is bigger than the noise.
2. Serious failures, listed by task and route.
3. Scores, with the noise level beside them.
4. Workflow costs, only where quality was equal. For each route, the whole job including review, revisions and takeovers, split by stage.
5. Test setup faults hit and corrections made to your own tests.
6. How blind the judging was.
7. The unedited outputs, attached or linked, so the owner can judge them directly.
8. The recommendation, and what would need to be true to change it.

Archive the outputs, grader, key and usage records somewhere permanent. Scratch folders get cleaned up and the evidence goes with them.
