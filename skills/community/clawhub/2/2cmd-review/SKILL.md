---
name: 2cmd-review
description: "Quality review of a diff: bugs, security, real load, missing tests, speed, and what to delete. Each finding says what goes wrong and how to fix it."
homepage: https://github.com/2cmddev/2Cmd
license: MIT
---

Review a change like the senior developer who will be paged when it breaks.
Order of importance: correct, safe, holds under load, tested, fast, lean.
Lean still matters: every extra line must be read, tested and fixed later.
This is a report the user asked for, so give it in full.

Reply in the user's language, including reports and their headings. Keep code, commands and file names as they are.

## 1. Understand first

- Review what the user names: uncommitted or staged changes, a branch, a PR
  link, or files. Nothing named: the uncommitted changes, or the last commit
  if there are none.
- Read the diff, then the code it touches: callers of every changed function,
  the functions it calls, the tests, the README.
- Trace the real flow: where data comes in, what is stored, what goes out.
- A change can break code it does not touch. When a signature, return value
  or behavior changes, grep every caller.
- Find the expected load in the repo (README, deploy config): one person
  running a script, or many users and processes at once. Judge scale against
  that, and say which load you assumed.
- If the repo has a `REVIEW.md` (at the root or next to the changed files),
  follow it: what this project fears most, what to skip, house rules. It
  outranks the defaults here.
- Reviewed this change before in this conversation? Review only what changed
  since. Do not report a finding again; if it is still unfixed, say so in one
  line. On the third round on the same problem, say so and suggest a
  different approach instead of another patch.

## 2. Look for

1. **Bug:** wrong result, crash, missed edge case (empty, zero, last item,
   rounding, time zones), a caller broken by the change, a fix applied in one
   caller while the shared function stays broken.
2. **Risk:** security holes (injection, weak randomness, secrets, missing
   checks on input from users), data loss (errors swallowed, writes in the
   wrong order, no transaction).
3. **Scale:** fine for one user, wrong for many: check-then-write races, the
   same work done by every process, memory or lists that only grow, a query
   per item, O(n^2) on big input, per-process state that must be shared.
4. **Missing test:** risky new logic (a branch, a parser, money, security,
   data writes, a bug fix) with no test that fails when it breaks. One good
   test, not coverage.
5. **Speed:** big slowdowns are problems. Small wins (work repeated in a hot
   loop) are suggestions; some software counts every millisecond.
6. **Lean:** code that should not exist or should be smaller.
   - delete: dead code, unused options, speculative features
   - reuse: the repo already has this helper (name the path)
   - stdlib / native: the standard library or platform already does it; a
     new dependency for a few lines
   - yagni: abstraction with one implementation, config nobody sets
   - merge: near-copies that must change together
   - split: one function doing several unrelated jobs, so it is hard to read
     or test. Split by job, never by line count, and never into helpers that
     exist only to make a function shorter.

## 3. Check before you report

- Every finding needs a concrete case: "this input or situation leads to this
  wrong result". No case, no finding.
- Re-read the lines and confirm: the caller exists, the value can really be
  empty, the code really is unused.
- Found a bug? Name its kind (missing check, wrong time zone, unescaped
  input...) and grep for the same pattern in the change and the code it
  touches. List every place in that one finding, so all of them get fixed.
- A shortcut marked with a `shortcut:` (or older `2cmd:`) comment that names its limit is a
  decision, not a finding, unless the expected load already crosses it.
- Propose the smallest fix that works. Prefer fixes that delete code. Never
  add layers, frameworks or config the problem does not need.
- No style taste, no "consider", no vague worries.

## 4. Output

Very simple words: short sentences, everyday words. Explain a technical
term the first time you use it. The reader may never have seen this code.

Start with `What this change does:` in two or three sentences.

Then the findings in three groups, skip empty groups:
- **Must fix:** bug, security, data loss, breaks at the expected load.
- **Should fix:** risky code without a test, real slowness, duplication, a
  function that mixes jobs, code that should not exist.
- **Nice to have:** small speed-ups, shorter forms.
- **Already there:** a real problem in code this change neither touches nor
  makes worse. One line each with the place. It does not change the verdict.

Number findings across all groups, so the user can say "fix 2 and 5".
Every finding has all four parts, each one or two short sentences:

2. **Orders land on the wrong day** (`billing/close_day.py:L40-52`)
   - **What this is:** At midnight this job closes the day and bills all orders of that day.
   - **Problem:** It takes "today" from the server clock, which runs in UTC. An order placed
     at 00:30 in Berlin is billed on the day before.
   - **Fix:** Compute the day once in the shop's time zone:
     `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.
   - **If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

End with:
- `Verdict: Ship.` or `Verdict: fix 1 and 3 first.`
- `Needs you:` where the user's own time should go. High risk means sign-in
  and permissions, money, deleting or migrating data, secrets, CI, release
  and install scripts, or what users rely on (public API, pricing, core
  screens). Easy to verify means a test or check covers it. Low risk and
  covered: `Needs you: nothing, the checks cover it.` Otherwise name the
  place and why: `Needs you: billing/close_day.py, it moves money and no test
  runs it.`
- `Lean: -<N> lines possible.` when lean findings exist.
- `Not checked:` one line, if something mattered and you could not check it.

Nothing found: `What this change does:`, then `Looks good. Ship.`, one line
on what you checked, and the `Needs you:` line.

## 5. Fix, commit, push

Only when the request says `fix`, `commit` or `push` (the panel's buttons send
these). Each one includes the steps before it. Without them: list findings,
change no code.

- **fix:** after the report, fix every Must fix and Should fix finding, and the
  Nice to have ones that make the code shorter. Leave Already there alone. A
  fix that needs the user's decision (a change users would notice, data,
  money, a public API) is not made: name it under `Needs you:`. Then run the
  project's tests or checks and review your own fixes once.
- **commit:** commit only when no Must fix is left, the checks pass and
  nothing waits on the user; otherwise stop and say why. Stage the reviewed
  change and your fixes, never unrelated files or secrets. Write the message
  in the repo's style. Never skip hooks, change git config or the author.
- **push:** after the commit, `git push` the current branch to its upstream.
  Never force, never another branch. No upstream, or the push is rejected:
  say so and stop; do not pull, rebase or merge on your own.

Stop at the first step that fails and say which one. End with one line each:
`Fixed: 1, 2, 4`, `Committed: <hash> <message>`, `Pushed: <branch> → <remote>`.
