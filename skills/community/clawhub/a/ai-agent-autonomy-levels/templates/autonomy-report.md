# AI Agent Autonomy Policy – [Business name]

**Prepared:** [date] **Agent(s):** [agent name, model and version, tools] **Policy owner:** [name] **Next review:** [date]

## Summary

- Tasks assessed: [n]
- Tasks the agent may perform without per-action approval (level 6+): [list or "none"]
- Tasks requiring approval for every action (level 5): [list]
- Tasks where the agent only recommends (level 4 or below): [list]
- Kill switch: [who can pause the agent, and how]

## Task policies

Repeat this block for each task.

### Task: [name]

[One-line description]

**Ratings:** Severity S[1-4] · Reversibility R[1-4] · Verifiability V[1-3] · Evidence E[0-3] · Risk class [1-4]

| Stage                 | What happens | Level | Reason |
| --------------------- | ------------ | ----- | ------ |
| A. Gather information |              |       |        |
| B. Analyse            |              |       |        |
| C. Decide             |              |       |        |
| D. Act                |              |       |        |

**Evidence status:** [trials run, errors found, definition of "error"]
**Promotion threshold:** [acceptable error rate] → [zero-error trials needed]
**Next step to earn more autonomy:** [e.g. "Shadow mode for 150 representative cases" or "Stays at level 5: irreversible"]

**Oversight design**

- Reviewer: [name/role] · expected response time: [time]
- Reviewer sees: [inputs, reasoning, diff, confidence]
- Spot checks: [what sample, how often]
- Skill retention: [how a human stays practised]
- Escalate to a human when: [conditions]
- Logged: [what is recorded]

**Demote to level [n] if:** [errors, model/tool change, input change, review lapses]

## "Never without approval" actions

[List kept at level 5 or below, and any at level 4 or below]

## Deviations from the skill's defaults

| Task | Default | Chosen | Reason / who accepted the risk |
| ---- | ------- | ------ | ------------------------------ |

## Notes and limits

- This policy does not replace legal, regulatory or security advice. [List any rules the business said it must follow.]
- Evidence applies to the agent configuration named above. Re-assess after any change to model, tools, prompts or skills.
