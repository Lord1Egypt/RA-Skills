---
name: ai-agent-autonomy-levels
description: Decide how much autonomy an AI agent should get for each business task - suggest-only, human approval, veto window or fully automatic. Applies the Sheridan-Verplank 10 levels of automation, Parasuraman's four-stage model and Bainbridge's Ironies of Automation to produce a per-task autonomy policy with approval gates, human-in-the-loop oversight and evidence-based promotion and demotion rules. Use when setting AI agent permissions, deciding what an agent may do without asking, designing human-in-the-loop review, planning an AI automation rollout, or auditing agent guardrails in OpenClaw, Hermes, Claude or any other agent.
license: MIT
---

# AI Agent Autonomy Levels

Decide, task by task, how much an AI agent may do on its own, what a human must approve, and what evidence is needed before the agent gets more freedom.

The method rests on human-factors research that predates modern AI and still applies to it (full citations in `references/research-basis.md`):

- **Sheridan & Verplank (1978)** – 10 levels of automation, from "human does everything" to "computer acts and ignores the human".
- **Parasuraman, Sheridan & Wickens (2000)** – automation can be set at a different level for each of four stages: gathering information, analysing it, choosing an action, carrying it out.
- **Bainbridge (1983), "Ironies of Automation"** – the more you automate, the harder the human's remaining job becomes: monitoring rare failures is hard, and skills fade without practice.
- **Parasuraman & Riley (1997)**, **Lee & See (2004)**, **Skitka, Mosier & Burdick (1999)** – people over-trust or under-trust automation; trust should be calibrated to measured reliability; reviewers tend to accept automated suggestions without checking them (automation bias).
- **Hanley & Lippman-Hand (1983)** – the "rule of three" for judging a zero-error track record.

The scoring rubric and default caps in this skill are a practical synthesis of that research. The papers do not prescribe these exact numbers; treat them as sensible defaults the business can tighten or relax with evidence.

## When to use

- "What should our agent be allowed to do without asking?"
- Setting permissions or approval rules for an agent (OpenClaw, Hermes, Claude, custom).
- Designing a human-in-the-loop review step.
- Planning a phased rollout: what to automate first, and how to earn more autonomy safely.
- Reviewing an existing setup after an incident, a model change or a new use case.
- An agent checking its own next action when no policy exists (see "Runtime mode for agents").

## When not to use

- Questions about which AI tool or model to buy. This skill decides autonomy, not vendors.
- Purely technical security hardening (sandboxing, secrets, network rules). Do that too, separately; autonomy levels do not replace it.
- Legal or regulatory compliance decisions. Regulated work (finance, health, employment, credit, legal advice, safety-critical systems) may carry its own mandatory rules; the user must confirm those with a qualified professional. This skill can sit on top of such rules but never overrides them.

## Core model

### The 10 levels (Sheridan & Verplank, 1978; as tabulated by Parasuraman et al., 2000)

| Level | What the agent does                                       | Plain name          | Typical agent setting                   |
| ----- | --------------------------------------------------------- | ------------------- | --------------------------------------- |
| 1     | Nothing; the human does all of it                         | Manual              | Agent not used                          |
| 2     | Offers a full set of options                              | Options             | Brainstorm / research mode              |
| 3     | Narrows the options to a few                              | Shortlist           | Draft-only                              |
| 4     | Suggests one option                                       | Recommend           | Draft-only, single proposal             |
| 5     | Executes its suggestion **only if the human approves**    | Approve-to-act      | "Ask before acting"                     |
| 6     | Gives the human a limited time to **veto**, then executes | Veto window         | Auto-run after a hold period            |
| 7     | Executes, then **always** informs the human               | Act-and-notify      | Auto-run with a notification per action |
| 8     | Executes; informs the human only if asked                 | Act-and-log         | Auto-run, logs available on request     |
| 9     | Executes; informs the human only if it decides to         | Act-and-self-report | Auto-run, agent chooses what to report  |
| 10    | Decides and acts entirely on its own, ignoring the human  | Fully autonomous    | **Not recommended for business use**    |

Key boundaries:

- **Levels 1–4**: the agent never touches the outside world. Errors cost only review time.
- **Level 5**: the first level where the agent acts. A human is the last gate.
- **Level 6 and above**: the agent acts without a human gate. Every error reaches the world before anyone looks.
- **Level 8 and above**: the human may not even know the action happened.

### The four stages (Parasuraman, Sheridan & Wickens, 2000)

A task is not one decision. Split it into stages and set a level for each:

| Stage                      | Question                         | Example (customer refund request)             |
| -------------------------- | -------------------------------- | --------------------------------------------- |
| A. Information acquisition | What data does the agent gather? | Reads the email, looks up the order           |
| B. Information analysis    | What does it conclude?           | "Order arrived damaged, within refund window" |
| C. Decision selection      | What does it choose to do?       | "Refund in full"                              |
| D. Action implementation   | Does it carry it out?            | Issues the refund, emails the customer        |

Stages A and B can usually run at high levels because they do not change anything. Stages C and D carry the risk and are where approval gates belong.

Caution: if nobody ever checks the analysis in stage B, the agent is effectively making the decision in stage C, whatever level C is set to.

## Inputs to collect

Ask the user for these (or extract them from what they already provided). Do not guess values that change the result; ask.

For the business:

1. What the business does and who the agent's actions can affect (staff, customers, suppliers, the public).
2. Which agent(s) and tools are involved, and what the agent can technically access (email, payments, files, CRM, social accounts, code, admin settings).
3. Who is available to approve or veto, and how fast they typically respond.
4. Any rules the business must already follow for this kind of work (internal policies, industry regulation). Record them; do not interpret the law.

For each task:

1. Task name and a one-line description.
2. What happens in each stage A–D.
3. The worst plausible mistake, and who it would hurt.
4. Whether that mistake can be undone, how, and how fast.
5. How quickly a human could check the agent's output for correctness.
6. Track record: has this agent (with this model and these tools) done this task before? How many times, with how many errors?
7. Volume (per day/week) and how much input varies from case to case.

## Procedure

Work through the steps in order. Do the steps for each task separately.

### Step 1 – Inventory and split

List every task the agent does or will do. Split each into stages A–D. If a task bundles a low-risk part and a high-risk part (e.g. "draft and send the invoice"), split it into two tasks so the low-risk part can run at a higher level.

### Step 2 – Rate the task

Rate each dimension. When unsure between two ratings, choose the riskier one.

**S – Severity of the worst plausible error**

- S1 Trivial: internal only, noticed and fixed in passing.
- S2 Moderate: rework, minor inconvenience to a customer, small and recoverable cost.
- S3 Serious: meaningful money lost, a customer harmed or lost, private data exposed, public embarrassment.
- S4 Critical: risk to someone's safety, health, livelihood or legal rights; large financial loss; legal liability.

**R – Reversibility**

- R1 Undo is instant and complete (e.g. a draft, a label, a calendar hold).
- R2 Undo takes effort but is complete (e.g. restoring from a verified backup).
- R3 Only partly reversible (e.g. an email can be followed by a correction, but it was read).
- R4 Irreversible (e.g. money sent, data deleted with no backup, a public post already copied, a message to many people).

**V – Verifiability**

- V1 A human can confirm correctness in seconds.
- V2 Takes minutes and ordinary knowledge.
- V3 Takes expert knowledge or significant time, or errors are subtle.

**E – Evidence of reliability on this exact task** (same agent, model, tools and prompt/skill set)

- E0 None.
- E1 Some trial runs, below the threshold in Step 4.
- E2 Meets the threshold in Step 4 in a trial (shadow mode or approve-to-act).
- E3 Met the threshold and has stayed within it in normal operation over a sustained period the business considers representative (e.g. covering the busy season and the unusual cases).

**Risk class = the higher of S and R.** (S2 + R4 is class 4: an irreversible action needs the strictest handling even if each instance seems minor, because it cannot be caught and fixed.)

### Step 3 – Apply the default caps

Take the **lowest** of the two caps below for stages C and D.

**Cap by risk class**

| Risk class | Highest level for decide/act stages | Notes                                                                                                                                                                              |
| ---------- | ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1          | 9                                   | Level 7 is still preferable while trust is being built.                                                                                                                            |
| 2          | 7                                   | Every action reported, so errors are seen.                                                                                                                                         |
| 3          | 6                                   | Only if the veto window is real (see below); otherwise 5.                                                                                                                          |
| 4          | 5                                   | Human approval for every action. For decisions about a specific person's safety, health, money, job or legal position, keep the agent at 4 (recommend only) and let the human act. |

**Cap by evidence**

| Evidence | Highest level                           |
| -------- | --------------------------------------- |
| E0       | 4 (the agent proposes; it does not act) |
| E1       | 5                                       |
| E2       | 6                                       |
| E3       | Risk-class cap applies                  |

**Verifiability adjustment.** If V3, an approval step (level 5) gives weak protection: reviewers who cannot easily check tend to approve what the system suggests (automation bias). Either lower the decide stage to 3 or 4 so the human forms their own judgement, require the agent to show its evidence and reasoning, add a second reviewer for S3–S4, or redesign the task so its output is easier to check.

**Level 6 requires a real veto window.** Use level 6 only if a named person reliably sees the pending action and can stop it within the window. If nobody watches the queue, level 6 is level 7 in practice; rate it that way.

**Stages A and B** may run at any level up to 9 unless gathering the information itself has side effects (paid lookups, contacting people, accessing data the agent should not see). If it does, treat that part as an action and rate it.

**Level 10** is not assigned. A business always needs a way to see and stop what its agents do.

### Step 4 – Set the evidence threshold for promotion

Ask the business: "What error rate on this task is acceptable?" Then use the **rule of three** (Hanley & Lippman-Hand, 1983):

> If an agent makes **zero** errors in **n** independent, representative trials, you can be about 95% confident its true error rate is below roughly **3 ÷ n**.

| Acceptable error rate | Zero-error trials needed (approx.) |
| --------------------- | ---------------------------------- |
| 10%                   | 30                                 |
| 5%                    | 60                                 |
| 2%                    | 150                                |
| 1%                    | 300                                |
| 0.1%                  | 3,000                              |

Notes:

- Trials must be representative: include hard and unusual cases, not just easy ones.
- If any errors occur, the rule of three no longer applies. Either extend the trial or compute a proper binomial confidence interval (e.g. Wilson interval); a few errors in a small sample usually means the evidence is not yet enough.
- Define "error" before the trial starts (e.g. "any output the reviewer had to change in substance").
- For S4 tasks, low error rates may still be unacceptable: the cap by risk class stays regardless of evidence.

### Step 5 – Plan the evidence path

Earn autonomy in this order, never skipping a step for class 3–4 tasks:

1. **Shadow mode (level 3–4):** the agent proposes; the human does the work as usual and compares. Count disagreements and errors.
2. **Approve-to-act (level 5):** the agent acts after approval. Track how often the human edits or rejects.
3. **Veto window or act-and-notify (level 6–7):** only once the threshold is met and the risk-class cap allows.
4. **Higher levels:** only for class 1–2 tasks with sustained evidence.

### Step 6 – Design the human's job (Bainbridge's ironies)

Automation changes the human's work rather than removing it. For every task at level 5 or above, specify:

- **What the reviewer sees.** Show the proposed action, the inputs it used, the agent's reasoning and any uncertainty – not just "Approve? Y/N". For edits to existing content, show a diff.
- **Workload.** Avoid making "watch for rare failures" someone's main job; sustained vigilance for rare events is something people do poorly. Prefer alerts for anomalies, sensible batching and rotation.
- **Rubber-stamp signals.** Track approval rate, edit rate and time spent per review. Near-100% approval with very short review times can mean the agent is excellent – or that review has become a formality. Spot-check approved items to tell the difference.
- **Skill retention.** Bainbridge's central irony: when automation fails, the human must handle the hardest cases, with skills that have faded from disuse. Keep someone practised – for example, have a human do a sample of cases manually on a regular schedule, or review a sample in depth.
- **Escalation.** Tell the agent to stop and ask when inputs are outside what it has seen, when it is uncertain, or when the case touches a "never" rule.
- **Kill switch.** Name who can pause the agent and how.
- **Audit trail.** Log every action at level 5 and above: what, when, on what basis, who approved.

### Step 7 – Set demotion and re-evaluation triggers

Autonomy is not permanent. Lower the level (usually back to 5, or to 4 for serious cases) and re-run the evidence path when any of these happen:

- An S3 or S4 error, or a near-miss that would have been S3–S4.
- The agent's **model, version, tools, prompts or skills change**. Evidence earned by one configuration does not transfer automatically to another.
- The task's inputs change materially: new product, new customer segment, new policy, new language, new data source.
- The error or edit rate rises above the threshold.
- The reviewer changes, or the review step stops being done properly.

Schedule a periodic review even when nothing has gone wrong.

### Step 8 – Write the policy

Produce the report using `templates/autonomy-report.md`. Give every task a level per stage, the reason, the evidence status, the next step to earn more autonomy (or why it stays capped), the oversight design and the demotion triggers.

## "Never without approval" defaults

Unless the business explicitly decides otherwise after reading this skill's reasoning, keep these at level 5 or below:

- Sending or moving money, issuing refunds, changing prices or invoices.
- Signing, accepting or changing contracts or terms.
- Deleting, overwriting or bulk-editing data.
- Changing accounts, permissions, passwords, security or access settings.
- Messages to many recipients at once, or anything public (posts, reviews, press).
- First contact with a new external party.
- Anything that commits the business to something it cannot cheaply undo.

And at level 4 or below (the agent recommends, a human decides and acts):

- Decisions about a specific person's employment, pay, credit, health, safety, housing or legal position.

## Runtime mode for agents

When an agent loads this skill to judge its **own** next action and the user has no written autonomy policy:

1. Rate the action's severity (S) and reversibility (R) using Step 2.
2. If risk class is 3 or 4, or the action is on the "never without approval" list: stop, describe the exact action and its effect, and ask for approval.
3. If risk class is 1 or 2 and the user has asked the agent to work on this task: proceed, then report what was done.
4. If uncertain about the rating: treat it as the higher class and ask.
5. If the user has a written policy, follow it. If the policy seems to allow something this skill rates class 4, follow the policy but mention the concern once.

## Worked example (illustrative)

A small e-commerce business wants its agent to handle refund requests. Volume about 40/week. No track record yet.

| Stage                           | Rating                            | Level                    | Reason                                            |
| ------------------------------- | --------------------------------- | ------------------------ | ------------------------------------------------- |
| A. Read email, look up order    | No side effects                   | 9                        | Read-only                                         |
| B. Assess eligibility           | Checked at approval               | 7                        | Reviewer sees the reasoning in stage C            |
| C. Choose refund amount         | S3 (money), R4 (paid out), V1, E0 | 4                        | No evidence yet                                   |
| D. Issue refund, email customer | Same                              | 4 → 5 after shadow trial | Money is irreversible; human approves each refund |

Evidence plan: the business accepts at most a 2% error rate, so about 150 consecutive representative cases with zero substantive corrections in shadow mode before moving stage D to 5. Because R4 keeps the risk class at 4, stage D stays at level 5 permanently unless the business chooses to accept the risk for, say, refunds under a small amount – in which case split that into its own task and rate it separately.

Oversight: reviewer sees order, photo evidence, policy clause and proposed amount; edits are logged; a weekly sample of approved refunds is re-checked; any wrong refund drops the task back to shadow mode.

## Common mistakes

- **One level for the whole agent.** Set levels per task and per stage.
- **Approval as a formality.** An approval step the reviewer cannot or does not check is not oversight.
- **Promoting on impressions.** "It seems good" is not evidence. Count trials and errors.
- **Keeping evidence after a model change.** A new model or tool set restarts the evidence path.
- **Testing only easy cases.** Trials must include the unusual inputs the agent will meet in production.
- **No way to stop it.** Every agent above level 5 needs a named person with a kill switch.
- **Assuming more autonomy is the goal.** The goal is the right level. Many tasks belong at 4 or 5 permanently.

## Files in this skill

- `SKILL.md` – this file: the method.
- `references/research-basis.md` – the research behind each rule, with full citations and what each source does and does not say.
- `templates/autonomy-report.md` – the output template for the policy.
- `README.md` – human-facing overview and installation.
