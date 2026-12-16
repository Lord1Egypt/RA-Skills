---
name: writing-for-astra
description: Write or revise skills, AGENTS.md and task instructions for GPT-6.3 Astra. Use when deciding which instructions change behavior and which the model can do without.
---

# Writing for Astra

Start with the current prompt and one real task. What should the person using the result be able to do? Name the observable result, the evidence that would prove it and a plausible failure a superficial check would miss.

## Decide what the agent needs

Keep shared constraints where every reader sees them. Give each rule one home, next to its exceptions. Put a conditional procedure behind a link that says when to follow it and what to find. If an agent keeps missing the link, fix its trigger before copying the procedure into the root.

For a skill, describe the distinct requests that should select it. Check a nearby request that should go elsewhere. For OpenClaw, use [OpenClaw skill mechanics](references/openclaw-skill-mechanics.md) to check visibility, precedence and real invocation. For a separate Codex target, use [Codex skill mechanics](references/codex-skill-mechanics.md).

Preserve exact formats, project conventions, access boundaries and ordering that affect correctness. Leave implementation choices open elsewhere. Keep a term if it names a precise idea. Keep the actual limits if a shorter word would blur them.

## Write for the situation

- **Judgment.** Give the evidence that could change the decision. A challenge calls for checking the claim, correcting a mistake or explaining why the conclusion holds.
- **Unattended work.** Define the result and how to verify it. Allow another authorized approach if one fails. Finish independent work and identify the remaining blocker. Ask before changing the promised outcome.
- **Visible progress.** If the interface shows updates, specify a useful cadence and the findings that warrant interruption. Skip empty updates while waiting.
- **Writing for others.** Name the reader, purpose and action. Separate private working context from what the recipient needs.
- **Animation.** Describe movement, timing and physical constraints. Specify a technology only when the delivery format requires it.

## Test each cut

Remove one broad style, formatting or process instruction at a time. Compare the same ordinary, ambiguous and failing tasks with the production model, reasoning effort and tools held fixed. Hide the version labels when comparing outputs. Inspect the actions too. A correct answer from the wrong account fails. Did the agent reach the right source, respect boundaries and finish the real job?

Keep a rule when removing it causes a regression or loses a requirement another supported reader needs. If you only checked the text, say that. A shorter prompt alone proves no behavioral gain.
