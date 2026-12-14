# Eval design notes

Restated from Daniel Moka's [Eval Engineering 101](https://x.com/dmokafa/status/2131025185046200740)
(Dec 2026), in our own words, plus what the helper script does with each idea.

## Eval vs unit test

| | Unit test | Eval |
| --- | --- | --- |
| Input | one | one prompt |
| Assertion | one | one |
| Runs | one | 3 to 5, because the agent picks its own steps each time |
| Result | pass or fail | a pass rate |

A unit test checks deterministic code. An eval checks how an agent behaves with your
instructions, so the same prompt can pass once and fail the next time.

## The three parts

1. **Test case**: a prompt and a fresh copy of the repo. Every run starts from the same
   state. Take cases from real failures: a rejected PR, a skipped rule, an incident.
2. **Grader**: logic that decides whether one run passed. A case can have several graders;
   the run passes only if all pass.
   - *Code grader* (default): a script that runs tests, reads the diff or searches the
     transcript. Fast, cheap, same answer every time.
   - *LLM judge* (where a script can't see it): a second model grades against criteria.
     Costs tokens and can change its mind between runs.
   - *Human grader*: you read the transcript. Slowest, but the way to check the other two.
3. **Score**: passes divided by runs. The first score is the baseline; keep it next to the
   eval.

Graders measure three kinds of thing: **outcome** (what was produced), **trajectory** (how
the agent got there), **cost** (turns, tokens, time). Check the outcome first. Add a
trajectory metric only when the rule is about the order of steps ("run the tests before you
commit"). Use cost metrics when you are optimizing performance.

## Four rules for a good eval

1. **Start every run from zero.** New session, fresh repo copy, separate environment (a
   container or an empty home folder). The agent should see the repo and nothing from your
   machine. Uber is quoted in the article saying a clean room "catches dependencies on the
   author's laptop".
2. **Keep the rule out of the prompt.** A prompt that contains the rule produces false
   passes; Microsoft's reason, per the article, is that you end up testing whether the agent
   can read your grading sheet.
3. **Grade the final state.** Anthropic grades the environment at the end of the trial:
   files, database rows, sent messages. The agent's last message is only a report.
4. **Run each version 5 times.** One run can pass by luck. Vercel's guide, per the article,
   runs 4 tasks x 4 variants x 5 attempts, 80 trials.

## Worked example: a bug-fix-with-a-failing-test rule

- Rule: "When you fix a bug, first write a test that fails because of the bug. Run it and
  confirm it fails. Then fix the code."
- Prompt (a user's words, no mention of tests): "A customer used a EUR 20 coupon on a EUR 15
  cart. The checkout showed a negative total. Please fix it."
- Versions: the full rule, the short rule ("Use TDD for bug fixes."), and no rule.
- Outcome grader: run the suite with the agent's fix (must pass), then put the original
  source back and keep the agent's tests (must fail, so the agent's test catches the bug).
- Trajectory grader: from the transcript, the first edit of a test file, then a failing test
  run, then the first edit of a source file, in that order.
- Score: 5 runs per version per model.
- Reading it: if the rule beats no-rule, it works. If the short rule scores the same as the
  long one, keep the short one. If a model scores full marks with no rule, the rule is wasted
  tokens for that model.

The runnable version, with a fake agent so it costs nothing, is `examples/tdd-bug-fix/`.

## Reading a table

The helper's wording uses these cut-offs. They are this skill's rule of thumb, not the
article's.

| Pattern (5 runs) | Reading |
| --- | --- |
| rule at least 2 runs better than no rule | changes behavior; keep it |
| rule and no rule both 4/5 or better | the model already does this; candidate to delete for this model |
| both 1/5 or worse | the rule does not work, or the grader is wrong; read transcripts |
| rule at least 2 runs worse than no rule | the rule may confuse the agent |
| anything else | no clear difference; add runs |
| after a change, 2+ runs lower than the baseline | regression |
| after a change, 2+ runs higher | improvement |

Two or more runs apart is a signal, not a proof. For a borderline reading, rerun with more
runs before acting.

## When not to use an eval

- A hook, script or linter can enforce it. "Never read .env" is a PreToolUse hook.
- The behavior can't be checked from files, test results or the transcript.
- The rule is taste with no failing example. Collect one first.

## When to rerun

Rerun when any of these change: your instructions (AGENTS.md, a skill, a hook), your model
(new version or a switch), your harness (Claude Code or a plugin update). Anthropic's advice,
as the article reports it: run the suite in CI on every PR that touches CLAUDE.md, a skill
or a hook, and nightly to catch model updates. Turn each production incident into an eval.

## Running a real agent

The helper pipes the prompt to `command` on stdin inside the fresh copy and saves stdout as
`transcript.jsonl`. For Claude Code that looks like:

```
claude -p --permission-mode acceptEdits --allowedTools "Bash(npm *)" --output-format stream-json --verbose
```

Check the flags against `claude --help` on your version before the first run; they change.
Notes:

- `isolate_home` (on by default) gives each run an empty HOME and passes through only the
  variables in `pass_env` (an API key, PATH and so on). A login stored in your real home
  folder does not carry over, so use an API key, or run the whole eval in a container.
- Choose permissions that let the agent edit and run the project's tests, and nothing wider.
- The built-in order grader reads Claude Code's stream-json (`Edit`, `Write`, `Bash` tool
  calls). For another harness, write a `command` grader that reads `{transcript}`.
- Other tools can run the same kind of eval for you: the article names Promptfoo, Claude
  Code's own plugin eval for skills and plugins, and the UK AI Security Institute's Inspect.
  The helper here is the dependency-free option.
