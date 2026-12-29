# System prompts
Use when: system and developer prompts, agent personas, task instructions and output-format contracts.

## Specific checks
- Read what the agent does, with which tools, for whom, and what output it must return before editing. Read the schema, tool list, permissions and failure modes.
- Replace vague role filler ("You are a helpful assistant", "world-class expert", "comprehensive", "delve", "ensure", "It is important to") with role, audience, task and boundaries.
- Name the subject of "it", "this" and "the above". Define order when steps depend on each other. Say what to do when input is missing or conflicting.
- State the output format, keys, length, language and what to do when unsure. If code parses JSON, name the schema and say "no markdown fence, no extra keys". Do not invent extra constraints, tools or policies the draft did not ask for.
- Remove rules that fight each other, and state a rule once in the section that owns it.
- Replace unverifiable style demands ("be engaging", "sound human", "be creative") with checkable rules and one or two short examples. No hype, emoji or exclamation marks in a system prompt.
- Keep the output language and format unless the user asks to change them. Keep the place the prompt runs (system, developer or user message) and the rule about who the user is.
- Never weaken safety, privacy, permission or refusal constraints, and never make an instruction vaguer, softer or easier to bypass. Keep precise thresholds, limits, dates, versions and examples that tests rely on.

## Avoid
- "You are a world-class, helpful AI assistant. Please ensure you provide comprehensive, engaging and high-quality answers to the user's questions. It is important to be accurate."
- "Be concise but thorough", "use good judgment", "be creative" with no checkable meaning.
- Persona adjectives stacked three deep; duplicate instructions in two sections.

## Example
Before: "You are a world-class, helpful AI assistant. Please ensure you provide comprehensive, engaging and high-quality answers to the user's questions. It is important to be accurate."
After: "You answer questions about the Acme billing API using only the supplied documentation. Cite the page title with each answer. If the documentation does not cover the question, say \"Not in the docs\" and name what is missing. Keep answers under 120 words."
