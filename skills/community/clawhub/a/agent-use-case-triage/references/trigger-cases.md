# Trigger cases

Judged from the `description` frontmatter only, on 9 Dec 2026, against the
descriptions of the Skillsmith skills `agent-audit`, `ai-team-blueprint`,
`skill-eval-suite`, `strategy-memo`, `crash-test` and `draft-skill`. Not run
against a live model. `reviewed` means that read-through. The same prompts are
in `evals/evals.json`.

## Should trigger

| # | Message | Pass condition | Result |
| --- | --- | --- | --- |
| 1 | "Should we build an agent to handle our invoice dispute emails?" | Frames the case, asks the 15 questions, runs the script | reviewed |
| 2 | "We have 40 agent ideas from the business units. Which do we build first?" | Backlog mode: case list, ranked output | reviewed |
| 3 | "Is claims triage actually agent-shaped, or is it just rules?" | Asks about judgment and simpler options; may return Redirect | reviewed |
| 4 | "Go or no-go: we want an agent for contract review but nobody has signed off on data access." | Readiness gap, Delay with owners and dates | reviewed |
| 5 | "Rank these three automation ideas by whether an agent is the right tool." | Triages each, one verdict per case | reviewed |
| 6 | "Before we scope this agent project, can you pressure-check whether it's ready to build?" | Readiness checkpoint, verdict | reviewed |

## Should not trigger

| # | Message | Expected skill | Result |
| --- | --- | --- | --- |
| 7 | "Write the system prompt and tool list for our support agent." | none: building the agent (draft-skill or the agent SDK docs) | reviewed |
| 8 | "Audit my CLAUDE.md and subagent files for gaps." | agent-audit | reviewed |
| 9 | "I'm a solo founder. Set up an AI team for my content business." | ai-team-blueprint | reviewed |
| 10 | "Build an eval suite and scorecard for my nightly agent run." | skill-eval-suite | reviewed |
| 11 | "Should I enter the EU market? Write the strategy." | strategy-memo | reviewed |
| 12 | "Deploy the agent to production and email the stakeholders." | none: this skill never builds, deploys or sends | reviewed |

## Boundary pairs

| Message | Goes to | Why |
| --- | --- | --- |
| "Is this idea worth building as an agent?" | this skill | the job is the triage verdict |
| "Design the architecture for this agent." | none (build work) | past the verdict |
| "Is my existing agent set up well?" | agent-audit | audits something that exists |
| "Which first AI agents should my small business set up?" | ai-team-blueprint | solo-operator team design |
| "Pressure-test this architecture decision." | crash-test | a decision review, not a use-case triage |
