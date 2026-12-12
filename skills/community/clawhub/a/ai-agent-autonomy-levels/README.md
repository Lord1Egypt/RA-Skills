# ai-agent-autonomy-levels

**Decide how much your AI agent may do on its own – task by task – using decades of human-automation research instead of guesswork.**

An agent skill that turns "what should our AI agent be allowed to do without asking?" into a clear, per-task autonomy policy: suggest-only, human approval, veto window or act-and-notify. It also tells you what evidence you need before giving the agent more freedom, how to keep human review meaningful, and when to take autonomy back.

Works with any agent that reads the open `SKILL.md` format, such as OpenClaw, Hermes Agent and Claude. Instruction-only: no scripts, no APIs, no environment variables, no network access.

## Why

Businesses usually set agent permissions in one of two ways: everything needs approval (so approvals become a rubber stamp) or the agent gets broad access (so the first serious error reaches a customer). Human-factors research has studied this exact trade-off for decades in aviation and industrial control. This skill applies it.

## What it does

1. Splits each task into four stages – gather, analyse, decide, act – so low-risk parts can run freely while risky parts stay gated.
2. Rates each task for severity, reversibility, verifiability and evidence.
3. Assigns a level from the 10-level automation scale per stage, using conservative default caps.
4. Sets a measurable bar for earning more autonomy (the "rule of three": e.g. ~300 error-free representative trials to claim an error rate below 1% with about 95% confidence).
5. Designs the human's job so oversight stays real: what reviewers see, spot checks, skill practice, escalation, kill switch, audit log.
6. Defines demotion triggers – including model, tool or prompt changes, which reset the evidence.
7. Writes it all up as a policy document.

It also has a **runtime mode**: an agent can use it to judge its own next action and ask before anything risky or irreversible.

## Example prompts

- "Use ai-agent-autonomy-levels to decide what our support agent can do without asking."
- "Our agent drafts and sends invoices. What autonomy level should each step have?"
- "Audit our OpenClaw agent's permissions and write an autonomy policy."
- "We switched our agent to a new model. What should we re-check before keeping its current permissions?"

## Research basis

- Sheridan & Verplank (1978) – 10 levels of automation
- Parasuraman, Sheridan & Wickens (2000) – four-stage model of automation
- Bainbridge (1983) – _Ironies of Automation_
- Parasuraman & Riley (1997) – use, misuse, disuse, abuse of automation
- Lee & See (2004) – trust calibrated to reliability
- Skitka, Mosier & Burdick (1999) – automation bias
- Hanley & Lippman-Hand (1983) – the rule of three

Full citations, and a clear list of which rules are this skill's own design choices rather than findings from the papers, are in `references/research-basis.md`.

## Files

```
ai-agent-autonomy-levels/
├── SKILL.md                      # The method the agent follows
├── README.md                     # This file
├── references/
│   └── research-basis.md         # Sources, what they say and don't say
└── templates/
    └── autonomy-report.md        # Output template for the policy
```

## Installation

The skill is a folder. Place the whole `ai-agent-autonomy-levels` folder where your agent loads skills from.

- **OpenClaw:** install from ClawHub (`openclaw skills install ai-agent-autonomy-levels` or `npx clawhub@latest install ai-agent-autonomy-levels`), or copy the folder to `~/.openclaw/skills/`.
- **Claude Code:** copy the folder to `~/.claude/skills/` (all projects) or `.claude/skills/` (one project).
- **Claude apps:** zip the folder and upload it as a skill, where your plan and settings allow custom skills.
- **Hermes Agent and other agents:** copy the folder into the skills directory described in your agent's documentation.

## Limits

- Not legal, regulatory or security advice. Regulated work may have mandatory rules; follow those first.
- The default caps are deliberately conservative judgement calls built on the research, not values taken from it. Adjust them deliberately and record why.
- Autonomy levels complement technical controls (sandboxing, least-privilege access, backups). They do not replace them.

## License

MIT
