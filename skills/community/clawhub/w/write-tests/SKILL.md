---
name: write-tests
description: >-
  Author tests that catch regressions: new tests for risky behavior, regression tests for bugs, test-first development, and characterization tests for untested legacy code, each shown to be able to fail. Use this skill whenever the user says "write tests", "add tests", "test this", "add coverage", "unit test this function", "increase coverage", "add a regression test", "characterization tests", "TDD this", or "/write-tests" — even if they don't explicitly say "test skill". Do not use for diagnosing a failing test (use diagnose) or reviewing existing tests as part of a diff (use code-review).
---

# Write Tests

Write tests that fail when the behavior breaks. Coverage percentage and test count are not goals: a line executed by a test that can't fail looks protected and isn't.

## Workflow

1. **Baseline.** Run the existing suite in single-run mode (`CI=true`, `--run`, `--watchAll=false` or the repo's `test:ci`; watch mode never exits) and quote its summary. If it is already red, stop and tell the user, because new tests on a red suite prove nothing. A run you didn't observe is `not run`.
2. **Read the whole unit** and rank its behaviors by risk: how likely each is to be wrong, times what it costs. Error paths, money, auth, deletion, retry and idempotency, and date logic outrank happy paths. Three tests on a refund's rounding boundary are worth more than one happy path per method.
3. **Check existing coverage.** Search the test tree for the unit and read what is asserted. If the ranked behaviors are covered, cite the tests and stop; zero new tests is a valid result, and duplicates only make refactors break twice.
4. **Write the tests** to the shape below, following the strongest sibling test's fixtures, naming and assertion style.
5. **Prove each one can fail**, as described below.
6. **Report.** Run the full suite again and quote the summary. Lead with the tests that matter most, then what you left uncovered and why, and any suspected bugs you found.

## Shape

- One behavior per test, named as scenario plus outcome (`refund_over_balance_is_rejected`).
- Assert what a caller can observe: return values, errors, persisted state, calls across a real boundary. Don't assert internal call order or private state. A private method that needs its own tests may want to be its own module; mention that and don't force it.
- Before writing a test, name the production change that would make it fail, and ask whether that change is a bug or a decision. If only a deliberate decision would fail it (a constant's value, exact copy, private structure), test the behavior that depends on the decision instead: not `MAX_RETRIES == 5`, but "a failing call is retried 5 times and never a 6th".
- Derive expected values by hand, as literals or a table of them. An expectation computed by the code under test always passes.
- Test your contract, not the framework's: the route you register, the query you emit.
- Prefer a chosen assertion to a large snapshot, and polling or an injected clock to `sleep()`.
- To test a script, skill or config, run it against controlled input and check the output and exit code. Don't grep its source.

## Prove it can fail

**When you are also writing the behavior**, write the test first. Run it and quote the failure. It has to fail for the right reason: "expected 401, got 200" is red, while an import error or fixture crash is not. If it passes at once, it tests something that already exists. Then write the minimum code that turns it green, with the rest of the suite still green, and refactor after that.

**When the behavior already exists**, break it temporarily, confirm red, revert, confirm green, and quote both runs. Then check `git diff` on the production files: none of your mutations may remain, because the green suite won't catch one.

A test that stays green against broken code gets a better assertion or gets deleted. Before leaving a file, consider the realistic mutations: wrong constant, wrong branch, missing side effect, empty return, missing validation. Any that nothing would catch needs a test or a line in the report.

Don't weaken an existing assertion to make a failing test pass. Report the failure.

## Mocks

- Mock only boundaries you don't own: network, clock, filesystem, database, message bus, external SDKs. Mocking the unit's own collaborators to assert they were called makes the test fail on refactors and pass on bugs.
- Know the real method's side effects first, and mock at the level *below* the behavior under test. A mock that swallows the write your assertion depends on hides the break. If unsure, run against the real implementation once and look.
- Mirror the complete real response, not only the fields this test reads.
- When the mock setup outgrows the test, use an integration test. If the unit is hard to test at all, say so; that is design feedback, and `improve-codebase-architecture` (if installed) is the follow-up.
- Keep test-only methods such as `reset()` out of production classes; put them in a test utility.

## Untested legacy code

Write characterization tests before anyone changes it. Record what the code does for the ranked inputs, not what it should do. If an output looks wrong, pin it anyway with `// characterization: pins current (possibly wrong) behavior — see #issue` and report the suspected bug separately, since fixing it is a behavior change. [`safe-refactor`](../safe-refactor/SKILL.md) (if installed) takes over from there.
