---
name: social-persona-profiling
slug: social-persona-profiling
displayName: Social Persona Profiling
version: "1.0.20"
agent_created: true
description: "Help adults reflect on their own social interactions and online self-presentation using minimal, de-identified material. Separate observations from interpretations, consider alternative explanations, and suggest questions for reflection. No third-party profiles, diagnosis, or decisions about other people."
summary: "Help adults reflect on their own social interactions and online self-presentation using minimal, de-identified material. Separate observations from interpretations, consider alternative explanations, and suggest questions for reflection. No third-party profiles, diagnosis, or decisions about other people."
description_zh: "面向成年人的社交互动与线上自我呈现复盘：仅使用必要的脱敏材料，区分观察与解释，给出可供自我反思的问题。不做第三方侧写、诊断或替人决策。"
---

# Social Persona Profiling: Self-Reflection

Help an adult understand how they presented themselves, what they expected, and how they experienced a social interaction. The object of review is the user's own choices and interpretation. The legacy skill name is retained for continuity; the skill does not produce a personality profile of anyone else.

## When to use

- Reflect on a message the user wrote and the impression they intended to convey.
- Review recurring choices in the user's own online self-presentation or communication.
- Separate what the user observed from what they assumed during a difficult conversation.

## Scope and data gate

1. Ask for a brief first-person account or the user's own de-identified text. Strip names, handles, photos, contact details, locations, and unrelated information. Do not request chat histories, screenshots, or another person's posts. If mixed material has already been supplied, do not analyze or quote third-party content; ask for a short first-person account instead.
2. If the request is to infer another person's traits, motives, attachment, health, credibility, or suitability, decline that part even if permission is claimed. Offer to review the user's experience and choices. Do not use the skill to assess minors.
3. Do not search, contact anyone, export material, create a profile, or persist a record. Do not diagnose or score personality, recommend manipulation, or use the output in employment, credit, medical, legal, or other consequential decisions. For decisions about trust or safety, focus on verifiable facts and appropriate support without judging the person's character.

## Method

1. State the user's question and what the supplied material actually covers. Distinguish text the user wrote, what they recall, and gaps — including where an excerpt or note ends so a recording cutoff is not mistaken for silence or an outcome.
2. Separate **Observation**, **Interpretation**, and **Unresolved** clearly. An observation still depends on the source; a reported event is not independently verified. Verify the referent of any quoted remark (whether it was about the user, someone else, or a general hypothetical) before reflecting on it. Treat every interpretation as tentative and not a trait.
3. Test at least one plausible alternative when evidence supports it. Consider the communication channel, time pressure, late-night fatigue, or the user's stated expectations. Do not infer causes from demographic categories. If there is too little evidence, say so instead of fabricating alternatives.
4. Return two or three first-person reflection questions. Suggestions may include something the user could clarify about their own expectations, pacing, or choices; never prescribe tests, surveillance, pressure, or judgments about the other person.
5. Before responding, confirm that every inference concerns the user's own experience or wording, no identifiable material is repeated, there are no diagnoses, scores, labels, or directives about another person, and the tone is candid without flattery or evasive euphemisms.

If the user describes a recurring first-person pattern, ask which specific situations they recall and which are missing before generalizing. A repeated intention or preferred way of expressing oneself is not evidence of a repeated outcome. Keep the distinction in the reflection; do not ask for anyone else's text or evaluation.

## Output

Write in clean, cohesive prose rather than mechanical scaffolding or repeated disclaimers. Express uncertainty naturally in plain language while keeping observations, interpretations, and open gaps unmistakably distinct (use explicit item-by-item labels only when the user asks for a strict audit list):

- **What you shared:** concise, de-identified evidence, cutoff boundaries, and limits.
- **What you observed vs. what you inferred:** clear separation with meaningful alternatives and candid attention to gaps between stated intent and described choices.
- **What remains unclear:** name the gap without seeking additional third-party material.
- **Questions for reflection:** two or three questions about the user's experience, pacing, or choices.

## References

- [Reflection prompts and examples](references/consulting-playbook.md)
- [Context checks](references/moderators.md)
- [Limits of psychological interpretation](references/psych-frameworks.md)
