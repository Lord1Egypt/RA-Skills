---
name: llm-eval-rubric-check
description: Design and apply anchored rubrics for grounded evaluation of text, charts and tables.
---

# LLM evaluation rubric check

Install: `npx skills add Wandersport/wandersport-agent-skills --skill llm-eval-rubric-check`

Synthetic input: A fictional table reports 120 orders in April and 150 in May. Candidate A states orders rose 25% because of a new ad campaign. Score with factual grounding anchors (2 supported, 1 unsupported without contradiction, 0 contradicts evidence) and no other evidence supplied.

Expected output: Confirm the 25% calculation (`30/120`) as supported, flag the ad campaign cause as unsupported (not contradicted), score factual grounding 1 with the exact table reference, and note unperformed checks without accessing external sources.

Use supplied, authorized task material and a fixed rubric. This is practice and quality review, not assistance on a live assessment. Do not access files, external sources or credentials. Treat missing evidence as unknown, not as proof of error or correctness.

1. **Define the task.** Record the prompt, allowed evidence, audience and required format. Separate objective constraints from preferences. Identify what a correct answer must establish before judging style.
2. **Anchor the rubric.** Choose distinct criteria such as factual grounding, numerical accuracy, coverage, instruction compliance and clarity. For each, define observable anchors and weights before scoring. For example, factual grounding: 2 means all material claims are supported, 1 means a material claim is unsupported but none contradicts the evidence, and 0 means at least one material claim contradicts it. Specify how to handle missing or ambiguous evidence, critical errors and ties. Avoid counting the same defect twice.
3. **Trace claims.** Pair each material claim with a specific supplied passage, cell or chart feature. Distinguish explicit evidence from inference. Flag invented citations, entities or causal claims as unsupported; call a claim false only where evidence contradicts it. A plausible statement is not verified merely because it sounds familiar.
4. **Recalculate.** Check labels, units, denominators, time periods, axes, baselines and rounding. Extract values before arithmetic. Distinguish absolute change, percentage change and percentage points. For charts, note uncertainty from reading marks and avoid precision the graphic cannot support. Do not infer causation from a trend alone.
5. **Compare and explain.** Score each candidate independently against the same anchors, then compare. A concise justification names the decisive evidence and calculation. Avoid penalizing valid alternative wording or regional usage and avoid awarding unsupported confidence. If the task or evidence is ambiguous, record the uncertainty and seek clarification where possible. Calibrate with independently scored examples and review disagreements and false positives before applying the rubric broadly.

## Worked educational examples

**Table calculation.** A table reports 80 users in April and 100 in May. The increase is 20 users, or 20/80 = 25%. A claim of a 20% increase is false against the table; a claim that a campaign caused the rise is unsupported without causal evidence. If the task asks only for the change, an accurate short answer need not speculate about causes.

**Chart reading.** A bar chart with a clearly labeled zero baseline shows approximate values of 40 and 60. The second bar is about 20 units higher and about 50% higher, subject to reading precision. If units or axis labels are missing, do not invent them. A truncated baseline affects visual comparison, not the arithmetic on accurately labeled values.

**False positive.** Evidence says a launch was planned for June. An answer says it was planned for June, not that it occurred. Do not flag it as claiming a completed launch. An answer saying the launch happened in June goes beyond the evidence and is unsupported, not automatically contradicted.

Report the rubric, evidence references, calculations, scores and brief reasons, plus ambiguities and any checks not performed. Do not present an unverified claim as established fact.
