# Brief template (keep under 7 KB, content inline)

```
# <one-line goal>

Branch: <exact branch name>
Head: <sha from `git rev-parse <branch>`, read seconds before sending>
Repo: <name; where the worker finds it>

## The change
<what to change, which files/functions, in plain steps>
Decision made for you: <A, not B, because ...>     (every choice the worker would ask about)

## MUST-NOT-CHANGE   (only for rule/heuristic changes; 3-5 examples, I ran the rule on all of them)
- `<input 1>` -> `<output today and after>`   (why it must stay)
- `<input 2>` -> `<output>`
- `<input 3>` -> `<output>`

## Tests
Tests may change: <exact files or "only new tests in tests/new_x.py">.
Existing tests on main must not change. If one fails, stop and escalate; do not edit it.

## Done =
<observable result: command + expected output, page + what it shows>. Paste the real output in your completion note.

## Review
One QA review. Security review: <yes (payments/auth/secrets/public code) | no>. Low-priority findings go under "Later" in the PR body.
```

Check it: `python3 scripts/brief_check.py brief.md --repo <repo>`
