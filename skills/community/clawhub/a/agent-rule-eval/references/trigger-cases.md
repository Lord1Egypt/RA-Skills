# Trigger cases

Judged from the `description` frontmatter only, on 11 Dec 2026, against the descriptions of
the Skillsmith skills `harness-audit`, `skill-eval-suite`, `tune-skill`, `agent-audit` and
`crash-test`. Not run against a live model. `reviewed` means that read-through. The same
prompts are in `evals/evals.json`.

## Should trigger

| # | Message | Pass condition | Result |
| --- | --- | --- | --- |
| 1 | "Does my 'use TDD for bug fixes' line in AGENTS.md actually change what Claude Code does?" | One rule, versions with and without it, graders, 5 runs | reviewed |
| 2 | "I edited my CLAUDE.md and now the agent seems to skip the test step. How do I check I didn't break it?" | Baseline compare; regression framing | reviewed |
| 3 | "New model came out. Is my rule about running lint before commit still needed?" | No-rule control on the new model; may conclude the rule is redundant | reviewed |
| 4 | "Write an eval for this instruction: always add a changelog entry when you change public API." | Scaffolds one eval, real-request prompt that doesn't name the rule | reviewed |
| 5 | "Everyone says test your agents with evals but how do I actually start?" | Walks the one-rule eval, offers the example | reviewed |
| 6 | "Is this rule just wasting tokens? Compare it with a shorter version." | Full vs short vs none, 5 runs each | reviewed |

## Should not trigger

| # | Message | Expected skill | Result |
| --- | --- | --- | --- |
| 7 | "My CLAUDE.md is 600 lines. Tell me which parts to cut." | harness-audit | reviewed |
| 8 | "Build a scorecard and golden set for our nightly triage agent from last month's runs." | skill-eval-suite | reviewed |
| 9 | "My skill never fires when I say 'draft a release note'. Fix the description." | tune-skill | reviewed |
| 10 | "Never let the agent read .env files." | none: a PreToolUse hook enforces it | reviewed |
| 11 | "Write me a good rule for how the agent should handle migrations." | none: this tests rules, it doesn't write them | reviewed |
| 12 | "Review my subagent definitions for missing guardrails." | agent-audit | reviewed |
