# Manager round checklist

Run every 20-60 minutes while workers are active. One line per task in your report.

1. `crew.py sweep --commands`. Work the list top to bottom.
2. For each stuck task, find out why from facts: its events (`crew.py show T3 --events`), the worker's last output, the branch or PR. Then move it and check that it moved.
3. Escalations: answer with a decision now (`crew.py answer`).
4. "Done" claims: open the evidence yourself (run the test, open the page, read the diff). Only then agree.
5. Loops: split the task, give exact files and the fix, or reassign. Never resend unchanged.
6. Duplicates: keep one, fail the other with "duplicate of Tn".
7. Waiting on a human: deadline set? Asked once? Past the deadline: fail it plainly.
8. Urgent new work for a busy worker: add it as a child of what they are doing now.
9. Spend: `crew.py spend --report`. Anything over budget: move work to a cheaper model or pause.
10. Check what the workers changed outside review (uncommitted edits to live code, config). Back it up and ask once.
11. Reply: what changed, what needs the human, one line per task.
