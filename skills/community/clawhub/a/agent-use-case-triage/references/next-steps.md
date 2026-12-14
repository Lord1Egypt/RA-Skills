# After a Build verdict

Only when the user asks to continue. This is a short map of what the source
article describes next, in our words. The article is the place for detail.

## Day one

Start the slow things first: access requests, a test environment that mirrors
production, and the security and architecture review. They depend on other
teams and often outlast the build.

## Discovery

- Observe the work end to end in sessions with the experts, and record baseline
  numbers (volume, cycle time, error rate, a quality measure).
- Start a requirements doc on day one even though most of it is empty. Its gaps
  set each session's agenda. Sections: business problem and impact, current
  workflow, agent scope, guardrails and human review, evaluation and success
  criteria, security and governance, roles, risks and timeline.
- Redraw the process with the agent in it, then design the agent: triggers,
  tools, decision points, escalation paths, sub-agents.

## Acceptance criteria (agree in writing before building)

Accuracy targets and how they are measured; a short list of critical errors the
agent must never make or must always catch; human checkpoints on high-risk or
irreversible actions; which systems it can read, write or never touch; how it
is triggered and how people override it; business metrics with baselines. Lock
the bar before production testing; a moving bar is a common cause of late
go-lives.

## Evals, in short

Build a golden set from real cases. Freeze inputs as the agent sees them, match
production proportions, keep the reasoning and not only the label, version and
lock the set, keep a held-out set, settle sensitive-data handling first. Weight
graders by what an error costs. Fix the most common failure cluster first, not
the most recent case.

## Go live and after

Run in production shadow mode beside the current process before go-live. Record
the go or no-go with evidence, name an owner, a rollback trigger and a trained
team, plan the rollout, and keep the instructions and the SOP in step.

For these steps, hand off: evals for a live loop to `skill-eval-suite`,
auditing the built agent to `agent-audit`, pressure-testing the architecture
decision to `crash-test`.
