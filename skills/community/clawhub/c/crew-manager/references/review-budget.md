# Review budget policy

Reviews cost as much as builds. One night, 78 of 169 tasks were reviews of reviews.

1. Every change gets exactly ONE review: QA, by a worker other than the builder.
2. Add a security review only when the change touches payments, authentication, secrets or public-facing code. Run it in parallel with QA, on the same commit, not after.
3. Never review a review. Never re-review an unchanged head (same sha = same verdict).
4. Low-priority findings (style, naming, small hardening) go in the PR body under "Later". A scheduled cleanup batches them into one PR. Never file one follow-up task per finding.
5. The lead decides when a second pass is warranted, and says why in the note.
6. QA must run the code or open the page and attach the output; reading the diff is not QA.
7. If QA changes existing tests to make a change pass, stop: that needs the lead (`done --tests-edited`).

Spot check weekly: tasks whose title starts with "Review" or "QA" divided by all tasks. Above about 30% means something is looping.
