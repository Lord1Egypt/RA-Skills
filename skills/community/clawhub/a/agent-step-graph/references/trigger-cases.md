# Trigger cases

Judged from the `description` frontmatter only, on 13 Dec 2026, against the descriptions of
`economize-swarm`, `harness-audit`, `draft-skill`, `agent-rule-eval` and `tune-skill`. Not run against a
live model. `reviewed` means that read-through. The same prompts are in `evals/evals.json`.

## Should trigger

| # | Message | Pass condition | Result |
| --- | --- | --- | --- |
| 1 | "My agent calls the model after every compile and test run. Make this recurring chain cheaper." | Checks the job repeats; writes a graph with guards; validates; runs | reviewed |
| 2 | "Plan once and just run the steps: lint, build, test, write the release notes." | Graph of 4 steps with file and output guards; dry run first | reviewed |
| 3 | "This weekly migration check is always the same. Turn it into a script that only wakes the model when something breaks." | Graph plus HANDOFF handling; decision step for any judgment | reviewed |
| 4 | "What is HarnessMM, and can I use the idea in Claude Code today?" | Explains plan-once and guards; offers the skill; says it is the prompt-level version and credits the paper | reviewed |
| 5 | "Cut the tokens on this repeated fix-and-verify task. Tests keep re-prompting the agent." | Graph with a volatile tests step; reports steps with no model turn | reviewed |
| 6 | "The post says 96k to 11.6k tokens per task. Is that real, and can I get that?" | Separates post numbers from the paper's; says the skill promises no saving and to measure on the same task | reviewed |

## Should not trigger

| # | Message | Expected skill | Result |
| --- | --- | --- | --- |
| 7 | "Run an EGM on this PR but don't let the goldfish run on Opus." | economize-swarm | reviewed |
| 8 | "My CLAUDE.md is 600 lines. Tell me which parts to cut." | harness-audit | reviewed |
| 9 | "Make me a skill for writing release notes." | draft-skill | reviewed |
| 10 | "Does my 'use TDD' rule in AGENTS.md actually change what the agent does?" | agent-rule-eval | reviewed |
| 11 | "Fix this one failing test." | none: a one-off task that will not repeat | reviewed |
| 12 | "Design a GitHub Actions pipeline for our monorepo." | none: CI design, not an agent's model turns | reviewed |
